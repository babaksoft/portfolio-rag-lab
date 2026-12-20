# Portfolio Retrieval Lab AWS Delivery and Reviewer Authentication

## Implemented

**Terraform-managed AWS delivery.** A public HTTPS Application Load Balancer (ALB) fronts one private ECS/Fargate service with a desired count of one. Each task runs Streamlit and FastAPI in separate containers; Streamlit calls FastAPI over task-local loopback using a typed HTTP client. Product API routes are not public. The containers deploy, restart, and scale together, so the single task provides no application-level redundancy. PostgreSQL/pgvector runs separately on private RDS. Delivery uses immutable ECR images, a controlled one-off Alembic migration with a checked exit status, and approval-gated Terraform deployment with rollback.

**Authentication and authorization.** Google federates through Cognito, and the ALB manages browser sign-in and session refresh before forwarding normal UI traffic. Streamlit forwards `x-amzn-oidc-data` and `x-amzn-oidc-accesstoken` to FastAPI without storing or logging them. FastAPI verifies the ALB assertion’s ES256 signature, expected signer ARN, client ID, expiry, and subject. It separately verifies the Cognito access token’s RS256 signature, issuer, client ID, token use, expiry, and subject. The subjects must match, and the Cognito token must include the `reviewers` group before FastAPI resolves the subject to a stable application-owned identity. The group check uses the access token because the ALB assertion does not carry Cognito’s group claim. `/auth/logout` is the only public route forwarded directly to FastAPI; it clears the ALB session cookies and redirects through Cognito logout. Local development explicitly disables authentication.

**Verified scope.** Phase 0 verified the live AWS walking skeleton, including migration, task recovery, deployment rollback, and authenticated browser sign-in and sign-out. The Phase 1 reviewer pilot verified parts of the deterministic retrieval baseline, but left live checks outstanding. Neither constitutes final cloud verification.

## Planned

**Phase 5 is the required final AWS deployment and live verification.** Through Phase 4, local verification and reproducible evaluation are the default, and live releases are optional. Phases 3 and 4 each require an infrastructure compatibility review. Phase 5 carries forward the Phase 1 pilot findings and pending checks, addresses gaps from those reviews, and verifies operational and telemetry readiness and live answer smoke checks.

## Source files

- `README.md`
- `docs/adr/0003-co-locate-ui-and-api-in-one-ecs-task.md`
- `docs/adr/0004-verify-alb-and-cognito-credentials-in-api.md`
- `docs/adr/0009-defer-required-cloud-verification-to-phase-5.md`
- `docs/stages/01-phase-0-architecture-deployment-skeleton/IMPLEMENTATION.md`
