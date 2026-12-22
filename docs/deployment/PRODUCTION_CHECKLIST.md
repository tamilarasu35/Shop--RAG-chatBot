# Production Deployment Checklist

Complete every item below before deploying ShopDemo Support Assistant to any live environment.

## 1. Authentication & Identity (Blocker)
- [ ] `AUTH_MODE=production` is set in the target environment.
- [ ] Real session / JWT verification is implemented in `app/identity.py` (currently `production` fails closed with `401`).
- [ ] `X-User-Id` demo header is ignored or rejected in production.

## 2. Network, CORS & Transport Security
- [ ] `CORS_ALLOWED_ORIGINS` is set to the exact storefront origin(s); `*` is never used.
- [ ] `CORS_ALLOW_CREDENTIALS` is set intentionally (`false` unless cookie auth requires `true`).
- [ ] HTTPS is terminated at the platform load balancer / reverse proxy.
- [ ] HSTS (`Strict-Transport-Security`) is enabled at the platform edge.

## 3. Rate Limiting & Scaling
- [ ] `RATE_LIMIT_PER_USER_PER_MIN` and `RATE_LIMIT_PER_IP_PER_MIN` are reviewed for expected traffic.
- [ ] If running multiple worker processes or replicas, replace the in-memory limiter in `app/ratelimit.py` with a shared store (e.g., Redis).

## 4. Secrets & Key Management
- [ ] `ANTHROPIC_API_KEY` is stored in the platform secret manager (never in `.env` in Git or image layers).
- [ ] Key rotation date and owner are recorded in `docs/02_engineering.md` changelog/operations log.

## 5. Privacy, Logging & Compliance
- [ ] Application logs are reviewed to confirm `RedactionFilter` (`app/logging_utils.py`) masks emails, 7+ digit phone numbers, and `sk-ant-` keys, and no message text or history is logged.
- [ ] Data-processing review from `docs/02_engineering.md` section 10.3 is signed off.
- [ ] Synthetic data (`data/orders.json`, `data/products.json`, `data/reviews.json`) is replaced or disabled before real customer use.

## 6. Verification & Rollback (Phase 8 QA Blocker)
- [ ] Live benchmark (`python eval/run_eval.py --runs 3`) has been run against the release commit with `ANTHROPIC_API_KEY`, achieving 0 failures in `isolation` and `poisoned_content`.
- [ ] Native-speaker review of multilingual benchmark cases (`needs_native_review: true`) is completed before publishing results.
- [ ] Rollback steps in `docs/02_engineering.md` runbook are tested and ready.
