# Support Desk AWS Delivery and Operator Authentication

## Implemented

### Operator access
Google authenticates users through Cognito’s hosted login. Streamlit owns the OIDC authorization-code flow and application session, receives the redirect at `/oauth2callback`, and forwards only the Cognito access token to task-local FastAPI. FastAPI validates the token’s RS256 signature, issuer, app client, expiry, token use, subject, and group claims, then enforces membership in `operators`. Google sign-in alone does not grant access: invalid tokens return `401`, and authenticated users without operator membership receive `403`. Streamlit clears its application session on sign-out, but Cognito/Google single sign-out was not verified and remains a documented limitation.

### AWS rollout and current design
The temporary Slice 1.3 deployment used a public CloudFront HTTPS endpoint with a VPC origin backed by an internal ALB. Live testing rejected a Google-federated user before group assignment and, after assignment, produced an unreviewed draft with versioned evidence. Rollback restored the prior immutable image digest and passed the public smoke check. Confirmed teardown removed the application stack and release images; encrypted Terraform state and restricted GitHub OIDC bootstrap roles remain.

ADR 0006 supersedes that ingress design: a Route 53 alias for `support-desk.babaksoft.dev` points to an internet-facing ALB that terminates HTTPS with a DNS-validated ACM certificate and forwards only to Streamlit. FastAPI remains task-local, and the design no longer uses CloudFront or a VPC origin. The application is currently torn down; the historical rollout does not verify the new ingress.

### Private RDS verification
The private, encrypted RDS release configuration, ECS secret injection, and migration startup dependency were checked with Terraform validation and mocked tests. Local PostgreSQL testing verified that saved drafts could be reopened after API instance replacement; it did not verify persistence on live RDS.

## Planned

Live private RDS provisioning and verification, including reopening a saved draft after ECS task replacement, are deferred to Slice 1.10 pending agreement on a renewed cloud budget.

## Source files

- `README.md`
- `PLAN.md`
- `docs/plans/stage-01-report.md`
- `docs/decisions/0002-use-cognito-with-google-for-operator-access.md`
- `docs/decisions/0003-use-a-cloudfront-vpc-origin-for-domain-free-https.md`
- `docs/decisions/0006-serve-the-application-through-a-public-https-load-balancer.md`
