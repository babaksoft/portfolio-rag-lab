# AWS foundation

This directory owns the Terraform-managed Phase 0 AWS foundation, Cognito
identity boundary, application deployment, and GitHub Actions OIDC roles.

## Prerequisites and inputs

Install Python 3.12, Terraform 1.10 or newer (but earlier than 2.0), AWS CLI v2,
Docker, and `jq`. Use an AWS identity authorized to manage only the resources
in the reviewed plan.
The selected production home region is `us-east-1`; both Terraform roots set it
explicitly instead of inheriting a developer's AWS CLI default. Changing regions
after resources exist is a migration and requires a separately reviewed plan.

### IAM Identity Center authentication

Terraform's AWS provider and S3 backend both use the standard AWS credential
chain, including AWS CLI v2 IAM Identity Center profiles. Keep the profile and
SSO session configuration in the user-level AWS config, never in this
repository. Log in, select the profile for the current shell, and confirm both
the account and caller before any plan or apply:

```sh
export AWS_PROFILE=portfolio-rag
aws sso login --profile "$AWS_PROFILE"
aws sts get-caller-identity --profile "$AWS_PROFILE"
aws configure get region --profile "$AWS_PROFILE"
```

The profile's configured region may differ because Terraform passes
`us-east-1` explicitly. Do not set `profile` in provider or backend files: that
would couple shared infrastructure to one operator and would conflict with the
OIDC role credentials planned for CI/CD. An expired SSO session is repaired by
running `aws sso login` again; do not create long-lived access keys as a
workaround.

Use a dedicated infrastructure permission set where practical. Its effective
permissions must cover only the reviewed state and foundation operations. A
broad administrator-style permission set can bootstrap the first narrowly
scoped roles, but its use should be time-bounded and recorded rather than
treated as the normal Terraform identity.

The selected public domain is `babaksoft.dev`, and this application's hostname
is `portfolio-rag.babaksoft.dev`. Terraform looks up the shared public zone by
`hosted_zone_id` and manages the application and ACM validation records inside
it. A different account must supply its own delegated domain and hosted-zone ID.

Example files contain safe project defaults and account-specific resource names
that a new operator must review and replace. Never put credentials, database
passwords, or secret payloads in `.tfvars`, backend files, CLI arguments, or
committed files. RDS generates its master credential directly in Secrets
Manager, so the password does not enter Terraform configuration or outputs.

## Bootstrap remote state

The state bucket is intentionally a separate local-state configuration because
an S3 backend cannot create its own bucket. The bootstrap also owns two
protected customer-managed IAM boundaries: one caps the Terraform operator and
one is mandatory on every ECS execution or task role. It references the shared
account-level GitHub OIDC provider and owns the plan, image-publish, and
protected deployment roles because the production operator cannot modify its
own guardrail or trust path. The shared provider must expose the
`sts.amazonaws.com` audience before these roles are applied.

Copy `bootstrap/terraform.tfvars.example` to an ignored `.tfvars` file, review
the bootstrap plan, and apply it with the temporary administrative SSO profile
only after explicit approval:

```sh
export PORTFOLIO_RAG_BOOTSTRAP_PROFILE=your-administrative-sso-profile
aws sso login --profile "$PORTFOLIO_RAG_BOOTSTRAP_PROFILE"
export AWS_PROFILE="$PORTFOLIO_RAG_BOOTSTRAP_PROFILE"
aws sts get-caller-identity --profile "$AWS_PROFILE"

terraform -chdir=terraform/bootstrap init
terraform -chdir=terraform/bootstrap fmt -check
terraform -chdir=terraform/bootstrap validate
terraform -chdir=terraform/bootstrap plan -out=bootstrap.tfplan
terraform -chdir=terraform/bootstrap show bootstrap.tfplan
terraform -chdir=terraform/bootstrap apply bootstrap.tfplan
```

The bucket blocks public access, rejects non-TLS requests, encrypts objects,
versions state, and has Terraform destruction protection. Keep the bootstrap
state in a protected operator location; it contains no application secrets but
is required to manage the bucket.

Review `github_repository` and `github_oidc_subject_prefix` before applying
bootstrap changes. Read the immutable prefix from GitHub's repository OIDC
customization endpoint; it includes both owner and repository numeric IDs. The
plan and publish roles trust only the `master` ref beneath that exact prefix.
The deploy role trusts only its `production` GitHub Environment, and all three
roles require the GitHub token's audience to be `sts.amazonaws.com`. Apply
bootstrap changes only through the administrative path above; never create
access keys as a fallback for an unavailable OIDC role.

### Configure the Terraform operator permission set

The version-controlled operator policy template is
`bootstrap/policies/portfolio-rag-terraform-operator.json.tftpl`. Terraform
renders account, region, state, hostname, and exact hosted-zone values into both
the customer-managed boundary and an output for the permission set's inline
grant. Run the following commands from the repository root only after the
bootstrap has created the boundary and after setting `INSTANCE_ARN` and
`PERMISSION_SET_ARN` to the reviewed IAM Identity Center resources. The
bootstrap profile name is an operator-local input; the repository neither
requires nor assumes any particular name:

```sh
terraform -chdir=terraform/bootstrap output -raw \
  terraform_operator_policy_json \
  > /tmp/portfolio-rag-terraform-operator.json

aws sso-admin put-inline-policy-to-permission-set \
  --profile "$PORTFOLIO_RAG_BOOTSTRAP_PROFILE" \
  --region us-east-1 \
  --instance-arn "$INSTANCE_ARN" \
  --permission-set-arn "$PERMISSION_SET_ARN" \
  --inline-policy file:///tmp/portfolio-rag-terraform-operator.json

aws sso-admin put-permissions-boundary-to-permission-set \
  --profile "$PORTFOLIO_RAG_BOOTSTRAP_PROFILE" \
  --region us-east-1 \
  --instance-arn "$INSTANCE_ARN" \
  --permission-set-arn "$PERMISSION_SET_ARN" \
  --permissions-boundary \
    '{"CustomerManagedPolicyReference":{"Name":"PortfolioRagTerraformOperatorBoundary","Path":"/portfolio-rag/"}}'
```

After assigning the permission set, provision changes to account
`509399640122`, authenticate the `portfolio-rag` profile, and verify its caller:

```sh
aws sso-admin provision-permission-set \
  --profile "$PORTFOLIO_RAG_BOOTSTRAP_PROFILE" \
  --region us-east-1 \
  --instance-arn "$INSTANCE_ARN" \
  --permission-set-arn "$PERMISSION_SET_ARN" \
  --target-type AWS_ACCOUNT \
  --target-id 509399640122

export AWS_PROFILE=portfolio-rag
aws sso login --profile "$AWS_PROFILE"
aws sts get-caller-identity --profile "$AWS_PROFILE"
```

The operator can create project-prefixed roles only when the bootstrap-managed
ECS boundary is attached, and it can pass those roles only to ECS tasks. Its
certificate requests and DNS record changes are limited to the application
hostname and its ACM validation names. Regional write operations are limited
to `us-east-1`.
Its only KMS permission is `DescribeKey`, restricted by the
`alias/aws/secretsmanager` resource alias; RDS requires this read operation when
it creates and manages the database master-password secret.
Some VPC operations cannot be narrowed to not-yet-created resource identifiers;
the remaining exposure is therefore the enumerated network actions in that one
region, not general EC2 or account administration.

Copy `production/backend.hcl.example` to `production/backend.hcl`, use the
bucket output, and initialize with S3 native locking:

```sh
terraform -chdir=terraform/production init -backend-config=backend.hcl
```

The backend uses an S3 `.tflock` object. Terraform acquires it for state-writing
operations and releases it on completion. Do not use `force-unlock` until the
owning operation is confirmed dead; record and peer-review any forced unlock.
State recovery uses a known-good S3 object version, copied back only during a
documented incident with all Terraform writers stopped.

## Plan and apply

Copy `production/terraform.tfvars.example` to an ignored environment-specific
`.tfvars` file and review its selected domain, hostname, and boundary ARN. Run
the local structural checks, then create a saved plan:

```sh
./scripts/terraform_quality.sh
terraform -chdir=terraform/production plan \
  -var-file=production.tfvars \
  -out=foundation.tfplan
terraform -chdir=terraform/production show foundation.tfplan
```

Before approval, verify the account and region and review:

- only the application load balancer is publicly reachable, on TCP 443; no
  task, database, or secret has a public network path;
- the edge group forwards normal traffic only to Streamlit on TCP 8501; its
  only FastAPI path is `/auth/logout` on TCP 8000;
- application ingress is edge-group to TCP 8501 and TCP 8000, while database
  ingress is application-group to TCP 5432;
- IAM has no broad action except the resource-independent ECR authorization
  token call, and secret access names only the two runtime secrets;
- RDS is encrypted, single-AZ, backed up for seven days, and will take the
  uniquely named final snapshot configured for the next teardown;
- no secret values appear in configuration, outputs, or the plan;
- the plan has no unexpected replacement or destruction.

The expected production region is `us-east-1`. Do not approve a plan whose
provider or backend resolves to another region, even if the active CLI profile
defaults elsewhere.

Before reconstructing, confirm that the registrar delegates to the exact
public zone identified by `hosted_zone_id`. Use the same ID in the bootstrap
inputs before using the scoped operator for DNS writes. Review the saved plan
for DNS changes limited to the application alias and ACM validation record. If
older Terraform state still tracks the shared zone, the `removed` block releases
it from state while retaining the zone in Route 53.

Apply only the exact reviewed plan after explicit approval:

```sh
terraform -chdir=terraform/production apply foundation.tfplan
```

Afterward, confirm ACM reports `ISSUED`, RDS reports `available` and is not
public, and the route tables and effective security-group rules match the plan.
Database credentials come directly from the RDS-managed secret and must not be
copied into the application secret.

### Configure application credentials

Create a Google OAuth web application for the Terraform output
`cognito_google_callback_url`. Put its public client ID in the ignored
`production.tfvars` as `google_oauth_client_id`. Store the Google client secret
and OpenAI key in the application Secrets Manager value:

```json
{
  "google_oauth_client_secret": "replace-interactively",
  "openai_api_key": "replace-interactively"
}
```

Keep both values out of Terraform variables, saved plans, shell history, and
repository files. The `terraform_data.google_identity_provider` provisioner
reads it directly from Secrets Manager, writes the provider request to a
mode-0600 memory-backed temporary file, removes that file immediately after
Cognito accepts it, and never places the secret or a hash of it in Terraform
state. The ECS API task receives `OPENAI_API_KEY` through a Secrets Manager
reference to `openai_api_key`. For a cold reconstruction, apply the application
secret resource first and populate it interactively before reviewing the
complete saved plan.

The reviewed plan must create the user pool, managed-login domain, `reviewers`
group, Google provider reconciliation step, app client, ALB authentication
action, logout target, identity table migration, and task-definition trust
anchors. For an apply using the scoped operator, update the bootstrap boundary
and reprovision the IAM Identity Center permission set first.

After apply, add each approved Cognito user to the `reviewers` group. Merely
authenticating with Google is insufficient for API access. Group changes take
effect when Cognito issues a new access token; sign out and sign back in during
verification. Google supplies email ownership through its `email_verified`
claim, which the identity-provider mapping copies into the Cognito profile;
do not use Cognito's native one-time-code flow for a federated email address.

To rotate the Google secret, create a new Google credential, replace only the
Secrets Manager JSON value through an approved interactive operation, and run a
saved plan with:

```sh
terraform -chdir=terraform/production plan \
  -var-file=terraform.tfvars \
  -replace=terraform_data.google_identity_provider \
  -out=google-secret-rotation.tfplan
```

Apply that exact reviewed plan, complete a new sign-in, then revoke the prior
Google credential. A failed reconciliation leaves the current Cognito provider
configuration unchanged and must not be worked around by putting the secret in
Terraform.

## Publish and deploy the application

The API and UI repositories reject mutable tag overwrites. Choose a unique tag,
normally the full source revision, authenticate the restricted AWS profile, and
publish both images:

```sh
export AWS_PROFILE=portfolio-rag
aws sso login --profile "$AWS_PROFILE"
./scripts/aws_publish_images.sh "$(git rev-parse HEAD)"
```

Put that exact tag in both `api_image_tag` and `ui_image_tag` in the ignored
`production.tfvars`. Never use `latest`. Review ECR scan findings before
deploying; a critical finding blocks deployment until it is understood and
resolved.

The first deployment is deliberately staged so the ECS service cannot accept
traffic before the database migration succeeds:

1. Update and apply the bootstrap root first, using the administrative profile
   and the explicit approval process above. Reprovision the restricted
   permission set so its expanded ECS and load-balancer permissions take
   effect.
2. Create and review a production saved plan with
   `-var=service_desired_count=0`. Apply that exact plan only after approval.
   This creates the load balancer and task definitions while holding the
   service at zero tasks.
3. Run `./scripts/aws_run_migration.sh`. It starts the private one-off Fargate
   migration task, waits for it to stop, and fails unless Alembic exits zero.
4. Create a new saved plan from the normal inputs (desired count defaults to
   one), confirm the only expected service change is `0 -> 1`, and apply that
   exact plan only after approval.

For later deployments, publish a new immutable tag, update both image-tag
inputs, review the saved production plan, run the migration command, and then
apply the exact approved plan. Alembic revisions must remain backward-compatible
with the currently running task because the migration precedes replacement.
The ECS deployment circuit breaker rolls back a task that does not become
healthy, but it cannot undo a database migration.

After the Slice 6 bootstrap roles and protected GitHub Environment are active,
use the manually dispatched `Deploy production` workflow for routine releases.
Dispatch it from `master`; optionally provide another full commit SHA already
reachable from `master` to roll back. The workflow reuses images when that SHA
has already been published, rejects plans containing anything beyond the two
task-definition replacements and service update, and requires environment
approval before applying the saved plan. It runs
`./scripts/aws_run_migration.sh IMMUTABLE_TAG` so the migration task uses the
new API image rather than the previously deployed task definition.

The workflow calls `./scripts/aws_apply_deployment.sh` to retain the prior
service task definition, apply the saved plan, wait for stability, and compare
both running image digests with ECR. A failed apply or digest check restores the
prior task definition. The ECS deployment circuit breaker remains the first
line of rollback for a replacement that cannot become healthy.
Terraform retains superseded application and migration task-definition
revisions instead of deregistering them during replacement. This keeps prior
revisions available for rollback and avoids granting the deployment role
account-wide task-definition deregistration.
Because this emergency service restoration intentionally creates Terraform
drift, inspect the failed run and review the next saved plan before another
dispatch; do not update state by hand.

### Deployment smoke test

After ECS reaches steady state, perform all of these checks:

```sh
curl --fail --silent --show-error \
  "https://portfolio-rag.babaksoft.dev/_stcore/health"
aws ecs describe-services \
  --region us-east-1 \
  --cluster portfolio-rag-production \
  --services portfolio-rag-production
aws logs tail /ecs/portfolio-rag-production/api --region us-east-1 --since 10m
aws logs tail /ecs/portfolio-rag-production/ui --region us-east-1 --since 10m
```

Open `https://portfolio-rag.babaksoft.dev`, complete Google sign-in with a user
in `reviewers`, submit a message, and confirm the explicit placeholder response
appears. Confirm a signed-in user outside `reviewers` receives the bounded
authorization failure. Sign out, confirm the ALB session cookie is removed,
confirm the public `/signed-out` landing page loads without restarting
authentication, and verify its sign-in link starts a new authentication flow.
Confirm the same Cognito subject retains one internal identity across a second
session. Confirm the service reports one running
and one desired task, the target group reports one healthy target, API logs show
successful readiness checks, neither log stream contains a database password,
and the task has no public IP. Inspect browser storage, task configuration,
Terraform state/output, and logs for credential leakage. Inspect the effective
security groups: public ingress must be only edge TCP 443, edge-to-task traffic
only TCP 8501 and 8000, and task-to-database traffic only TCP 5432.

To test desired-count recovery, stop the current task with `aws ecs stop-task`,
then wait for the service to return to one healthy running task. This is an
intentional brief outage in the Phase 0 single-task topology and requires
explicit approval before running against the live environment.

### Rollback

Keep the prior immutable API and UI tags. To exercise rollback after deploying
a second version, restore both prior tags in `production.tfvars`, create and
review a saved plan, and apply that exact plan after approval. Wait for steady
state and repeat the complete smoke test. Do not attempt application rollback
when a non-backward-compatible migration has run; use the migration recovery
procedure appropriate to that reviewed revision first.

## Observability pilot

The pilot is off by default. It runs only Phoenix, Prometheus, and Grafana
from the local Compose stack on a private Ubuntu `t3.medium`. Cloud-init
installs Docker from its signed APT repository and configures the three
services. Docker waits for the separate 20 GiB encrypted gp3 data volume.
Phoenix and Prometheus retain seven days of data. Grafana stores its state
and generated initial admin credential on the same volume.

The host uses address offset 10 in the first private application subnet.
Confirm that the address is free when reviewing the first plan. On TCP 4318,
NGINX accepts only `POST /v1/traces` from the ECS application security group
and forwards it to Phoenix on loopback. Prometheus uses the private Cloud
Map name for the ECS service to scrape port 8000, including after a task
replacement. The telemetry UIs are bound to loopback and accessed through
Session Manager. CloudWatch and SNS continue to handle infrastructure alarms.

1. Use the existing manual infrastructure workflow with the administrative
   SSO identity for pilot enablement, removal, and manual plans while it
   is enabled. The routine Terraform
   operator's permissions boundary covers the application foundation and
   excludes EC2 instances, instance profiles, and Cloud Map namespaces.
   Apply the bootstrap read-policy update before using the GitHub app
   deployment workflow while the pilot is enabled.
2. Set `observability_enabled = true` in the local production inputs for the
   reviewed infrastructure plan. If using the GitHub app deployment workflow,
   set the repository variable `PORTFOLIO_RAG_OBSERVABILITY_ENABLED` to match
   the infrastructure state. The workflow still rejects infrastructure
   changes. For a live Phase 1 run, use application images that include the
   telemetry settings.
3. After the approved apply, get the target ID with
   `terraform -chdir=terraform/production output -raw observability_instance_id`
   and open an SSM session. Wait for `sudo cloud-init status --wait`. On this
   fresh host, run `sudo docker login dhi.io --username YOUR_DOCKER_ID` and
   enter the registry token at the prompt. Then run
   `sudo systemctl start portfolio-rag-observability` and
   `sudo docker logout dhi.io`. Repeat the sign-in and start on a replacement
   host. Terraform inputs and cloud-init carry neither the registry token nor
   the Grafana password.
4. Forward ports 6006, 9090, and 3000 as needed using separate SSM sessions.
   For Grafana, for example:

   ```sh
   PORTFOLIO_RAG_OBSERVABILITY_INSTANCE_ID=$(terraform -chdir=terraform/production output -raw observability_instance_id)
   aws ssm start-session --target "$PORTFOLIO_RAG_OBSERVABILITY_INSTANCE_ID" \
     --document-name AWS-StartPortForwardingSession \
     --parameters '{"portNumber":["3000"],"localPortNumber":["3000"]}'
   ```

   Open Grafana on `http://127.0.0.1:3000` and sign in as `admin`. Retrieve
   the initial password from
   `/srv/portfolio-rag-observability/secrets/grafana-admin` only in an
   authorized operator session. Check the Prometheus target, match the trace
   ID of a successful request and controlled failure to Phoenix, and check
   the dashboard. Stop the Compose unit, confirm the application still
   serves requests, then restart the unit and verify that telemetry resumes.
   Grafana alert thresholds and contact points are part of live verification.

Host replacements in the same Availability Zone reuse the data volume.
Disabling the pilot or fully tearing down production deletes the managed
volume. To retain telemetry, stop the Compose unit to flush writes, create an
EBS snapshot using the `observability_volume_id` output, and wait for it to
complete before applying the teardown plan. Set `observability_snapshot_id`
when creating a replacement volume to restore it. Review retention and delete
snapshots once the verification evidence is no longer needed.

## Cost and recovery assumptions

The default deliberately trades availability for Phase 0 cost: one NAT gateway,
one `db.t4g.micro` single-AZ RDS instance, 20 GiB gp3 storage with autoscaling to
100 GiB, one public Application Load Balancer, and one continuously desired
0.5-vCPU/1-GiB Fargate task after deployment. NAT hourly/data processing, RDS,
Fargate, load-balancer capacity, Route 53, CloudWatch ingestion/storage, ECR
storage, public IPv4, and data transfer can incur charges even when the
application is idle. Confirm current regional pricing with the AWS Pricing
Calculator before approval. Container Insights is enabled for operational
visibility and can add CloudWatch cost.

The single NAT gateway is an Availability Zone dependency, and the database has
no standby. RDS backups and a final snapshot improve recoverability but do not
provide high availability. ECR retains only the newest 20 images; CloudWatch
logs retain 30 days.

The production root is deliberately disposable while live test windows are
infrequent. RDS, the load balancer, and Cognito can be destroyed, accepting long
reconstruction times and loss of Cognito users and group membership to avoid
idle RDS, NAT gateway, load-balancer, and related charges. The shared Route 53
zone and its registrar delegation persist across teardowns.

Each reconstruction receives a timestamped RDS final-snapshot identifier and
application-secret name that later plans ignore. Retained snapshots and secrets
in their recovery windows therefore cannot block the next reconstruction or
teardown. Retain required state, final snapshots, immutable image references,
the Google OAuth credential, and the registered domain. Review and save a
complete destroy plan, then apply that exact artifact manually. The separately
bootstrapped Terraform state bucket and IAM permission boundaries retain their
`prevent_destroy` guards and are not part of routine production teardown.

Follow the [production lifecycle runbook](../docs/production-lifecycle-runbook.md)
for manual provision, smoke testing, rollback, suspension, and full teardown.
Never approximate a cold environment with targeted destroys, state removal, or
manual deletion of Terraform-managed resources.
