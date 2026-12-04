# Changelog

## Candidate verification correction · 2026-12-04

The school-pickup demonstration now performs both interruptions with optimized Python, reads the local counts while interrupted and after recovery, checks the persisted gateway acknowledgment and tests a premature household completion. An additional test exercises the normal and optimized interpreters.

## Portfolio edition 1.3 — 2026-12-04

The voluntary [household follow-up diary](docs/FOLLOW_UP_DIARY.md) compares 15 days of ordinary practice with 15 days of JARVIS and offers one retrospective check of actual use the following week. Daily counts can be kept locally without names or task content. A retry of a household measurement now returns its original value and time. Reusing that ID with a different value returns a conflict. The diary and API checks used fictional data.

| Component file | Previous SHA-256 | New SHA-256 |
|---|---|---|
| `components/household/docs/VALUE_TRIAL.md` | `e47a6bc014c8e6c9254efbfe60c59c25e23f8cf1076b2fbd0d370b47bd456b62` | `6522b2c3937efe5ef2ddc2f9c1e6b373b6bf14095fe1d4ee28e1d3d3497f85cf` |
| `components/household/jarvis/household.py` | `34e6fa8d4c3d7e7657cb01f8d704510b9d7937ac16853854db6751d35bf9dfdd` | `f2dfbdc85de29db94d0addcba9797564eaaec209bd7b8ca4587a57497908aaa4` |
| `components/household/jarvis/operations_api.py` | `f712437882917c1727b8178ccc32ee2544362434f73c5deb03e4bc6c7acf7891` | `650c2f1114da5f4afe0c58be5908e5eace0b7fdb583ebcf3861a12db12eae282` |
| `components/household/tests/test_operations.py` | `71791b8d37296982d5656881bc7f92e99b931f7e7ff4023fe758b608f515e3e0` | `0066ab71de4e11fc08be6e7bb34930207a545531802e10e63757f78bb827a9cf` |

## Portfolio edition 1.2 — 2026-12-04

The household service retains separate scheduled, dispatched, provider and browser evidence. Retried reports keep their first timestamp. Earlier records retain their available summary and unknown phases. The desktop browser exercise covers the public worker and HTTP receipt path using fictional reminders. See [the operator guide](docs/REMINDER_RECEIPTS.md).

| Component file | Previous SHA-256 | New SHA-256 |
|---|---|---|
| `components/household/jarvis/household.py` | `fb8e6c9f01bb2a20c000889f193dc1eacd3c242f0d248abcfb5839823d605d3b` | `34e6fa8d4c3d7e7657cb01f8d704510b9d7937ac16853854db6751d35bf9dfdd` |
| `components/household/jarvis/notifications.py` | `5d68f85df2a5803d7993e17a317d93eaee80dd39bd0dd6f848ad429d1d9fb559` | `a7fac1e7b1a4d54643f06554d7b82d3e9a6e4ed682e7bb1b9f58405f80a596c5` |
| `components/household/jarvis/runtime.py` | `5314f400551bcccb2d035b4c73081050cd2395f6acfbe3de9d695051574735b5` | `472f0fa94076dba1de6909ffb6b5c6962c439899871a80fa784da5e0ac9e30c2` |
| `components/household/jarvis/service_store.py` | `170d7829193855c4db6372342c4091492fd7fdaa1e947194b870bf2049e03db5` | `f4f9e424f83c30e1a7d62fe8c9e11089200c74b3b17e546c00e19feba3a86da0` |
| `components/household/scripts/check_push_worker.js` | `3ab6f283b3297db0daa90fffaeed65c17f168e4f52558d86506d7a4e67fbbf8a` | `d66668b30f6d57393ef852331e6c7a1e970b64dd90d8115252a145048d75c459` |
| `components/household/scripts/runtime_operator.py` | `14c5fef161bbeb5f55cc7274db676c3dfdd1e4c23e673ed37b97d085feff5914` | `6123bdf9d07e52d5e495d327c001d726f7f84d8d1f89120bc75a7c838fd0e1f2` |
| `components/household/web/sw.js` | `51fdc1741f06c5f9cd5e8692c4a6a483fb05f8e70a1c931028c602f5c345ba67` | `214c3c0e9fab94f78789680efe1c1bd76b91fd9f0ad3138ae28da3f74ab9223b` |

## Portfolio edition 1.1 — 2026-12-04

The household calendar now governs daily pace through display, queued commands and completion. Source revisions support duplicate delivery and a genuine later return to previously seen text. The household UI exposes the remaining routines and captures, and its service worker opens a fresh shell cache. A joined synthetic handoff and a mobile-size browser walkthrough are available in [the recovery case](docs/RECOVERED_HANDOFF.md). September's archived reference receipts retain their original scope.

Modified upstream-derived component bytes:

| Component file | September SHA-256 | December SHA-256 |
|---|---|---|
| `components/household/jarvis/cli.py` | `72589b41ddaa1b1728d45ca3bbefb10899568250eb220ce4755039f6445ef8a1` | `5781dee4b563f0aae218517e9eb7a30c2316f35f42a8751f9e238eba52d916dc` |
| `components/household/jarvis/household.py` | `bb02e1d1bfdb1966e1cfdb687c8e2b8f3c3500e523d2d4f112d3f898aaf1cf0f` | `fb8e6c9f01bb2a20c000889f193dc1eacd3c242f0d248abcfb5839823d605d3b` |
| `components/household/web/app.js` | `b0cf15d232693911ba921f7f4e8edb5e704b1467319564c4f3bb48a9e5141b86` | `2be329866968d7562561bcc1f65596ff636b2bb76c51fd0d9be06a7f3d0d8e82` |
| `components/household/web/index.html` | `52f2241ec7a4723ac2aded43dbac8f734e5f51f0ef50f30ef138143f2d4d426b` | `97e37229cb70a61d760dc5073b2afd4690e146358c343096946f5d69df0d6bac` |
| `components/household/web/sw.js` | `7316e99e5070b5de588372912d399d9800bd62660187048311d9dca68aea7a3f` | `51fdc1741f06c5f9cd5e8692c4a6a483fb05f8e70a1c931028c602f5c345ba67` |

## Portfolio edition 1.0 — 2026-09-28

Published a curated source edition of Household 3.2, Bridge 1.0 and the Spark
calibration skill. Added a portfolio case study, architecture, evidence policy,
redacted field register, open notification incident, security/contribution guidance,
root test/package tooling, static portfolio page, and CI.

This is a publication version, not a new household runtime version. Historical
nested archives and private screenshots are intentionally excluded. The current
implementation's local and live limitations remain in force. No live account
operation is part of publication.
