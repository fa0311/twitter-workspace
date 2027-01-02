# Handover: fa0311's X / Twitter OSS maintenance sandbox

Rules are in `CLAUDE.md`, non-derivable facts in `REFERENCE.md`, the maintainer's judgement calls in memory.
This file holds the environment, the routine and the current state. Past states: `git log -p -- HANDOVER.md`. Updated 2026-12-28.

## Environment

- The work runs in a Kasm desktop container (Ubuntu 26.04, user `kasm-user`, passwordless `sudo`, `TZ=Asia/Tokyo` while GitHub
  reports UTC) operated through T3 Code.
- Only git is durable. The image was rebuilt several times on 2026-11-16, and `/home/kasm-user` is the docker volume `agent_home`:
  it outlasts the container, but that day it was also replaced by an empty one, which took the clone, the venvs, the JRE, the
  browsers, every `node_modules` and Claude's session history with it. Chat scratch is under `/tmp/claude-1000/` and is wiped.
- The workspace is `/home/kasm-user/twitter-workspace`, a clone of fa0311/twitter-workspace: docs, `tools/` and `.claude/memory/` are
  tracked, the project repositories are submodules pinned at the commits in use (detached after a clone: switch to the default
  branch and pull before branching; TwitterInternalAPIDocument and x-client-transaction-id-pair-dict are moved by their own
  workflows, so their pins are always behind). Ignored and therefore only on this machine: `cookie.json`, `recordings/`,
  `tools/out/`, `screenshot/`, spec worktrees, `.pnpm-store/`.
- The image ships Node 26 with npm and pnpm 12 (pnpm switches to the version a repo pins in `packageManager`), uv with Python 3.14,
  `gh`, sops, age, jq, Ubuntu's ffmpeg 8.0.1 with `h264_nvenc` / `hevc_nvenc` on the host's NVIDIA RTX 3080 Ti, Google Chrome, Go
  and Rust. Not there: docker (images are checked by CI only), corepack, a second Node version.
- The home volume holds the rest: a Temurin 17 JRE in `~/.local/share/java` (`~/.local/bin` is first on `PATH`), the generator jar
  and the venv of `twitter-openapi/` with the strict generated client and Playwright (not a dependency of the repo), Playwright's
  Chromium in `~/.cache/ms-playwright`.
- `sh tools/bootstrap.sh` initialises missing submodules, restores memory into
  `~/.claude/projects/-home-kasm-user-twitter-workspace/memory/`, restores `cookie.json` from twitter-secrets, links it into
  `twitter-openapi/`, checks that it is @ptcpz3 and that signing works, and prints the install line for everything missing. On an
  empty home the printed lines, run top to bottom, bring all of the above back in a few minutes.
- Credentials: the maintainer's GPG key is mounted read-only behind `~/.gnupg`; `/usr/local/bin/git-gpg` (set as `gpg.program` in
  `/etc/gitconfig`) passes the passphrase from the environment, so git signs and sops decrypts twitter-secrets without anyone
  unlocking anything (REFERENCE, "Sandbox"). The CI age key is not on disk. `gh` runs on `GITHUB_TOKEN`; a GitHub error of
  2026-11-22 listed its scopes as `repo`, `workflow`, `read:user`, `read:project`, `write:discussion`, `write:packages` and
  `delete:packages` (this file said `public_repo` without `workflow` before; when that changed is unknown). It has no
  `read:org`, so a GraphQL-backed command that asks for it fails (`gh pr edit`): use `gh api` REST (REFERENCE, "GitHub and
  CI"). Every repository of the family is public.
- The container has a desktop (KasmVNC, `DISPLAY=:1`) with Google Chrome, and the session offers browser tools (chrome-devtools,
  cua-driver, the T3 preview). None of them has been used against X; the recording scripts drive Playwright's own Chromium.

## Layout

- `twitter-openapi/` spec repo. Its venv holds the strict generated client (`uv pip install ./python_generated`) and Playwright.
  A second checkout for validating two branches at once is a worktree next to it (`twitter-openapi-browser-only/` and
  `twitter-openapi-sweep3/` are the ignored names) with its own venv, generator jar and cookie link; none exists at the moment.
- `twitter_openapi_python/`, `twitter-openapi-typescript/`: clients; the generated package is a subdirectory with the spec as a submodule.
- `twitter-snap*/`: the renderer (reference consumer of the TS client) and its apps; `twitter_api_safe_relay*/`: relay and its skill;
  `TwitterInternalAPIDocument/` (drift detector only); `twitter-secrets/`, `x-client-transaction-id-pair-dict/`, `private_bot/`.
- Added by the maintainer on 2026-12-02 and maintained like the rest since 12-03 (daily survey, Dependabot merges,
  alerts): `latest-user-agent/` (files its own workflow writes), `twitter-openapi-docs/` (left as it is, REFERENCE),
  `twitter-tid-deobf-fork/`, and `x-client-transaction-id-generater/` →
  `x-client-transaction-id-extract-browser/` → pair-dict, npm dependencies in that order (the TS wrapper depends on the
  generater too). None of them has a PR check: Dependabot PRs are checked locally (State, 12-03 evening, says how).
- `tools/` local scripts (`tools/README.md`); `recordings/` raw X responses with `validate_args.json`, the offline set every spec
  change must pass at exactly 1.0 before a PR (absent here, see State); `screenshot/{date}/` renders for the maintainer.

## Routine

- twitter-openapi's nightly strict live test (`live-test.yaml`, cron 23:00 UTC; GitHub starts it between 11:00 and 13:30 JST) is the main drift signal. On a failure:
  reproduce it with a single GET, then diagnose as `CLAUDE.md` demands ("twitter-openapi is zero-tolerance": other samples of
  the operation with a positive control, the real web client when they cannot tell) and name the cause. Only a change of X is
  typed, from the raw responses: validate the recordings set, run strict once, PR. A sample that went bad or a cause that stays
  unknown is reported with what was checked, and the nightly stays red until the maintainer decides.
  A failure before the first `Try:` line with a proxy error is a proxy outage: `gh run rerun <id> --failed`.
- Recordings of X requests happen on the maintainer's instruction; placeholder values come only from them. Looking at what the
  real web client sends and gets for a page, without clicks, is not such a recording: it belongs to any diagnosis (REFERENCE,
  "Sandbox": the real Chrome).
- Release chains, each step after an LGTM unless delegated: spec merge → regenerate both clients (wrappers pin the spec hash) → the TS
  lockfile follow-up once npm has the generated package → twitter-snap release PR `update x.y.z` (version only; publish + Docker run on
  the merge) → twitter-snap-api lockfile bump (its Docker builds on push to main, no PR checks: `pnpm build` + `pnpm test` locally) →
  private_bot when the TS wrapper moved. twitter-snap-discord / -bookmarklet call the API over HTTP, nothing to bump.
- Dependabot: grouped in all seven repos (weekly version groups where they exist, one security group everywhere), ungrouped in
  TwitterInternalAPIDocument; merges are delegated everywhere (CI green or a local check, merge commit, relay at most once a day). Alerts GitHub cannot fix itself are handled by hand (REFERENCE, "GitHub and CI").
- Account use per day is in `CLAUDE.md`; a lock (`code 326`) is cleared only by the maintainer.

## Daily run

The maintainer asked for daily maintenance at 14:00 JST (2026-11-16), after the nightly. A T3 scheduled task, "Daily
maintenance", starts a fresh session in its own thread every day and works through this list with nobody present:

1. `sh tools/bootstrap.sh`, then the lines it prints.
2. The day's nightly; when GitHub has not started it by 14:00 JST, say so and go by the previous one. Failed: as in Routine;
   the fix is a PR only when the cause is established, otherwise the report carries the question.
3. Dependabot PRs in every repository: merged as delegated (Routine); a failing one is replaced by an own PR.
4. TwitterInternalAPIDocument's "Update Document" PR: `python3 ../tools/tiad_check.py` in its checkout. No anomaly: merged with
   a merge commit, `develop` stays. An anomaly: left open and reported; when operations disappear,
   `python3 ../tools/tiad_chunks.py <dir>` tells from the public scripts whether the web client still has them.
5. New Dependabot alerts: a PR when the fix is inside the parents' ranges, otherwise the reason goes into State. For the
   alerts State lists as open: whether a new release of the parent reaches the fix (`npm view <parent> version`).
6. New issues and PRs from others: read and reported, nothing is written on GitHub.
7. What an earlier merge made due in a release chain: the next PR is opened.
8. State in this file, with the date of this run on its first line ("new" above means since that date), commit, push.
9. A short report in Japanese: what changed, a direct link to every PR that waits for review, each with what it rests on
   (observed on which samples), what was not verified and what the maintainer has to decide, and the new X features that
   the day's translation strings, operations and feature switches reveal (only the interesting ones).

Unattended, only Dependabot PRs, own dependency bumps without a source change (CLAUDE.md) and TwitterInternalAPIDocument's
Update Document are merged. Every other PR, the run's own included, waits for the maintainer's review and is merged in the session where the LGTM arrives. The account is spent only on
what a failed nightly needs (single GETs, the control samples of the diagnosis among them; one page view without clicks when
the samples cannot tell a changed X from a wrong request; one strict run) and on the local check of a Dependabot PR;
recordings, sweeps and suites are never started by this run.

T3 starts the run in a worktree of this repository (`~/.t3/worktrees/twitter-workspace/<id>`, a branch of its own at
`main`, submodules checked out at their pins) and tells the session to stay there. That checkout has no `cookie.json`, venv
or jar. What worked on 2026-11-17: `sh /home/kasm-user/twitter-workspace/tools/bootstrap.sh` for the check of the home volume;
`ln -s /home/kasm-user/twitter-workspace/cookie.json` into the worktree root and into its `twitter-openapi/`, the jar copied
from the workspace's `twitter-openapi/`, then the "strict client" line of bootstrap in the worktree's `twitter-openapi/` (three
minutes with the warm uv cache); project branches are made in the worktree's submodules. The State commit goes out with
`git push origin HEAD:main`, followed by `git -C /home/kasm-user/twitter-workspace pull --ff-only` and `submodule update` there,
so that the workspace and the next worktree start from it. The runs since then got the same worktree back (branch
`t3/daily-maintenance-2026-11-17`) with the links, the jar and the venv in place; a submodule that `main` gained in
between arrives uninitialised (`git submodule update --init <path>`). Its branch stays where the last
scheduled run left it, behind `main` after a run by hand: `git fetch origin && git merge --ff-only origin/main` before
this file is read, and the spec checkout is on the branch of the last PR, with that run's answers in `cache/` (the
harness reads them again before its live calls: move them out once they are in `recordings/`). `recordings/` exists only in the
workspace, so new dumps go there and the offline set runs on rewritten paths, from the worktree's `twitter-openapi/`:
`jq -r '.[]' ~/twitter-workspace/recordings/validate_args.json | sed "s#^\.\./recordings/#$HOME/twitter-workspace/recordings/#" > args.txt`,
then `xargs -d '\n' -a args.txt uv run python ../tools/validate_dumps.py`.

The task lives in T3's state inside the home volume. When `list_scheduled_tasks` no longer shows it, create it again with
`schedule_task`: `fixed_time` 14:00, `bindToCurrentThread: false`, `freshSession: true`, and this prompt:

> Daily maintenance of fa0311's X / Twitter repositories: follow HANDOVER.md, section "Daily run", in
> /home/kasm-user/twitter-workspace (CLAUDE.md rules apply). Nobody is present: merge only what CLAUDE.md delegates (Dependabot
> PRs, TwitterInternalAPIDocument's Update Document); every other PR, your own included, waits for the maintainer's review.
> Finish with a short report in Japanese that links every PR waiting for review and tells which new X features the day's
> documents reveal.

## State (2027-01-02)
- Daily run of 2027-01-02, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  7886c8c). Account: four `HomeTimeline` GETs (two first pages, two second pages).
- Nightly of 01-02 (53213574345, 23:04 UTC on 01-01, 53823db): 131 `Try:` lines, failed on one point: `HomeTimeline` page 2,
  a limited-action `prompt` with `__typename` `BasicLimitedActionPrompt` and no `cta_type` (validated against
  `CtaLimitedActionPrompt`): the open point of 12-21 / 12-31, seen a third time. Four `HomeTimeline` GETs
  (`recordings/nightly_2027-01-02/`, first page + its second page, twice): 17 limited actions with a prompt, all `Reply` /
  `CtaLimitedActionPrompt`, no `BasicLimitedActionPrompt`. Still no recording of one, nothing typed, the nightly stays red;
  on which posts X sends it is unknown.
- Merged as delegated: TwitterInternalAPIDocument #1192 (Update Document, head 5a7f273; ec8dcef, `develop` stays),
  `tiad_check.py` against 411716b: no anomaly; only the two `MetaData.json` changed, so operations, queryIds, switches and
  strings are unchanged (web and X Pro). TwitterInternalAPIDocument #1193 (Dependabot coloredlogs 15.0.1 -> 15.0.2, uv.lock
  only; local check: `uv sync --frozen`, `gen_md_graphql` reproduces `docs/markdown/GraphQL.md`, ruff 82 = master; 26832fd,
  branch deleted).
- twitter-snap #154's `tests`, publish and Docker on cf234eb are green, alert #245 fixed.
- New alerts: twitter-snap #246 glob GHSA-w4g8-mp59-hhc3 (fix 15.0.14; 15.0.9 under the devDependency rimraf 6.1.6,
  `^15.0.9`): own lockfile-only bump twitter-snap #155 (glob 15.0.21, minimatch 11.0.33; locally frozen install, build,
  typecheck, lint = master, `--help`; 6 `unit-tests` green; merged a5eefc5, branch deleted; `tests`, publish and Docker of the merge
  and alert #246 not yet checked when this was written). Relay #140 minimatch
  GHSA-69rp-mmxg-f33g (fix 11.0.23) and #141 `@isaacs/nonrecursive-glob-match` (same GHSA, fix 1.1.11): lockfile-only, not
  opened for the reason of #122. private_bot #233 (`@isaacs/nonrecursive-glob-match` 1.1.10 under minimatch 11.0.3, pinned
  by webdav 5.12.1, still the latest): left open like #228 to #232. twitter-openapi-docs #196 js-yaml GHSA-2xrw-5p2q-h55j
  (fix 4.3.3): left open, the repo is left as it is. Dependabot's security updates for twitter-snap, the relay (twice) and
  private_bot failed (53092838722, 53094411676, 53132604510, 53134929681).
- Parents of the other open alerts unchanged (satori 0.67.2, puppeteer 26.3.0, `@modelcontextprotocol/sdk` 1.32.3, wxt
  0.21.5, linkedom 0.18.15, css-select 7.0.0, rimraf 6.1.7, node-html-parser 9.1.0, cheerio 1.2.0).
- No new issue or outside PR.
- Still due, not opened by this run (the relay's PR `test` logs in three times): the relay / mcp version bump so that #53
  (hono 4.13.26) reaches npm and the image; it could carry the domutils 4.1.2, glob and minimatch lockfile fixes. Open:
  `BasicLimitedActionPrompt`.

## State (2027-01-01)
- Daily run of 2027-01-01, by hand ("デイリーメンテナンスして欲しい"), in the workspace itself. No run of 12-31 left a State or a
  commit, and T3 lists the scheduled task with `lastRunStatus: failed`; why is not known. Account: two `HomeLatestTimeline`
  GETs, the eight tests of twitter-snap-api #41 once (renders with the cookie).
- Nightly of 01-01 (53052752025, 23:04 UTC on 12-31, 53823db): green, 131 `Try:` lines.
- Nightly of 12-31 (52858621142, 23:04 UTC on 12-30, 53823db): 130 `Try:` lines, 129 match lines all 1.0, failed on one
  point: `HomeLatestTimeline` (first page), a limited-action `prompt` with `__typename` `BasicLimitedActionPrompt` and no
  `cta_type`: the open point of 12-21, now seen a second time (then `HomeTimeline` page 2 of a strict run). Two
  `HomeLatestTimeline` GETs on 01-01 (`recordings/nightly_2026-12-31/`, 112 `TimelineTweet` each): 13 limited actions with a
  prompt, all `Reply` / `CtaLimitedActionPrompt` / `SeeConversation`, no `BasicLimitedActionPrompt`. Still no recording of
  one (the harness keeps no answer that fails to deserialize), so nothing is typed; on which posts X sends it is unknown.
- Merged as delegated: TwitterInternalAPIDocument #1191 (Update Document, head 411716b; 547b565, `develop` stays),
  `tiad_check.py` against f8fb804: no anomaly. Operations and queryIds unchanged (web and X Pro). Web client: default
  switches new `responsive_web_sports_leaders_search_enabled` (true) and `xchat_grok_bots_web_prompt_badge_enabled` (true);
  the account's `responsive_web_qp_boost_content_check_enabled` true -> false (X Pro too). Strings: the three "Super
  Follow" strings removed ("Super Followers", "People super following ...", the introduction text, which now says
  "subscribe to you"). twitter-snap-api #41 (Dependabot minimatch 11.0.21 -> 11.0.31, lock only; no PR checks: frozen
  install, `pnpm build`, `pnpm test:run` 8/8 with the cookie on the head; 04745a1, branch deleted), alert #139 fixed.
- New alerts, all minimatch: GHSA-p9q2-3w37-w9wr (fix 11.0.25) in twitter-snap #245, twitter-snap-api #139 and
  twitter_api_safe_relay #139; private_bot #231 (GHSA-49wm-jrhm-7jr8, fix 11.0.12) and #232 (GHSA-69rp-mmxg-f33g, fix
  11.0.23). twitter-snap: 11.0.21 under `@oclif/core` 5.1.18 (`^11.0.10`) and glob 15.0.9 (`^11.0.19`); own lockfile-only
  bump twitter-snap #154 (11.0.31; frozen install and build locally; 6 `unit-tests` green; merged cf234eb, branch deleted;
  `tests`, publish and Docker of the merge were still running and alert #245 still listed as open when this was written).
  twitter-snap-api's Docker build of 04745a1 is green. Relay: 11.0.20 under glob 14.0.9, lockfile-only, not
  opened for the reason of #122. private_bot: 11.0.3 pinned by webdav 5.12.1 (still the latest), left open like #228 to
  #230. Dependabot's security updates for twitter-snap, the relay and private_bot failed (runs 52684346562, 52770889712,
  53006472243, 52952425574).
- Parents of the other open alerts unchanged (satori 0.67.2, puppeteer 26.3.0, `@modelcontextprotocol/sdk` 1.32.3, wxt
  0.21.5, linkedom 0.18.15, css-select 7.0.0, rimraf 6.1.7, node-html-parser 9.1.0, cheerio 1.2.0).
- No new issue or outside PR.
- Still due, not opened by this run (the relay's PR `test` logs in three times): the relay / mcp version bump so that #53
  (hono 4.13.26) reaches npm and the image; it could carry the domutils 4.1.2, glob and minimatch lockfile fixes. Open:
  `BasicLimitedActionPrompt`.

## State (2026-12-30)
- Daily run of 2026-12-30, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  2b2eca7). Account: none.
- Nightly of 12-30 (52633245632, 23:04 UTC on 12-29, 53823db): green, 131 `Try:` lines.
- Merged as delegated: TwitterInternalAPIDocument #1190 (Update Document, head f8fb804; d3a75f4, `develop` stays),
  `tiad_check.py` against 3f9bed9: no anomaly. Operations, queryIds and en strings unchanged (web and X Pro). Default
  switches: new `payments_assets_currency_icon_variant` (empty), `payments_posts_lpf_p2p_web_countdown_seconds` (3),
  `web_commerce_checkout_outside_click_guard_enabled` (true); `complat_grok_bot_offer_campaign_ui_enabled` and
  `composer_ncii_attestation_enabled` false -> true, `complat_grok_bot_offer_campaign_benefit_ids` [] -> two ids. The
  account's values also gained `responsive_web_sports_leaders_search_enabled` (true; X Pro too).
- `@hono/vite-dev-server` 0.27.0 (12-28) moved to `@hono/node-server ^2.2.0`. Own bump twitter-snap #153 (0.26.1 -> 0.27.0,
  lock: node-server 1.19.20 -> 2.2.0; locally frozen install, build, lint, typecheck, the dev server answers `GET /` 200;
  6 `unit-tests` green; merged fa355f5, branch deleted; tests, publish (version unchanged) and Docker green), alert #224 fixed. node-server 2.2.0 declares
  `hono: ^4 || ^5.0.0-0`: the unmet peer that held twitter-snap on hono 4 (State 12-23) is gone; hono 5 not attempted.
- New alert private_bot #230 minimatch GHSA-p9q2-3w37-w9wr (fix 11.0.25), on 11.0.3 pinned by webdav 5.12.1 (still the
  latest): left open like #228 / #229. Its Dependabot security update failed (the known `security_update_not_possible` kind).
  Parents of the other open alerts unchanged except node-html-parser 9.1.0 (still `css-select ^7.0.0`), satori 0.67.2 and
  rimraf 6.1.7 (glob `^15.0.19`), none of which reaches an open alert's fix.
- No Dependabot PR, no new issue or outside PR.
- Still due, not opened by this run (the relay's PR `test` logs in three times): the relay / mcp version bump so that #53
  (hono 4.13.26) reaches npm and the image, optionally with the domutils 4.1.2 lockfile fix. Open: `BasicLimitedActionPrompt`.

## State (2026-12-29)
- Daily run of 2026-12-29, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  374da4f). Account: none.
- Nightly of 12-29 (52404826041, 23:04 UTC on 12-28, 53823db): green, 131 `Try:` lines.
- Merged as delegated: TwitterInternalAPIDocument #1189 (Update Document, head 3f9bed9; 474bce3, `develop` stays),
  `tiad_check.py` against 961610a: no anomaly. Operations, queryIds, switches (defaults and the account's values) and strings
  unchanged for the web client and X Pro; `InitialState.json` lost only the account's experiment entry
  `ncii_intimate_media_attestation_us_21021` (treatment, v2) behind `composer_ncii_attestation_enabled`, whose value stays.
- No Dependabot PR, no new alert, issue, outside PR or failed workflow since the last run. Parents of the open alerts
  unchanged (webdav 5.12.1 still pins minimatch 11.0.3; node-html-parser 9.0.25 still `css-select ^7.0.0`, the rest as on
  12-25).
- Still due, not opened by this run (the relay's PR `test` logs in three times): the relay / mcp version bump so that #53
  (hono 4.13.26) reaches npm and the image, optionally with the domutils 4.1.2 lockfile fix. Open: `BasicLimitedActionPrompt`.

## State (2026-12-28)
- Daily run of 2026-12-28, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  02d4c4b). Account: none.
- Nightly of 12-28 (52185406945, 23:04 UTC on 12-27, 53823db): green, 131 `Try:` lines.
- Merged as delegated: TwitterInternalAPIDocument #1188 (Update Document, head 961610a; fd2e8b3, `develop` stays),
  `tiad_check.py` against ec7b093: no anomaly; only the two `MetaData.json` changed, so operations, queryIds, switches and
  strings are unchanged for the web client and X Pro.
- No Dependabot PR, no new alert, issue or outside PR. Failed workflows since the last run: none besides twitter-openapi's
  soupsieve security update already listed on 12-27. Parents of the open alerts unchanged (webdav 5.12.1 still pins
  minimatch 11.0.3, the rest as on 12-25).
- Still due, not opened by this run (the relay's PR `test` logs in three times): the relay / mcp version bump so that #53
  (hono 4.13.26) reaches npm and the image, optionally with the domutils 4.1.2 lockfile fix. Open: `BasicLimitedActionPrompt`.

## State (2026-12-27)
- Daily run of 2026-12-27, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  01b408f). Account: none.
- Nightly of 12-27 (52022221617, 23:04 UTC on 12-26, 53064c8): green, 131 `Try:` lines.
- Merged as delegated: TwitterInternalAPIDocument #1187 (Update Document, head ec7b093; 0a61d2c, `develop` stays),
  `tiad_check.py` against 43b7009: no anomaly. Operations, queryIds, default switches and strings unchanged (web and X Pro);
  the account's values of `composer_ncii_attestation_enabled` and `web_home_sidebar_grok_bot_card_enabled` false -> true.
  twitter-openapi #163 (ruff 0.17.8, uv.lock; `build` green; 53823db). twitter-snap #151 (node-html-parser 9.0.23) and
  #152 (biome 2.6.12, hono; 6 `unit-tests` green each, #152 unchanged after #151; 9bf55d9, b44abe6; `publish` passed, version
  unchanged). twitter-openapi-typescript #198 (biome 2.6.12, typescript 7.0.2 -> 7.1.2, lock only; no PR checks, checked
  locally on master 2716df1 and the head: `npm ci`, `npm run build`, `npm run lint` 2 errors / 5 warnings / 1 info on both;
  the built `.js` / `.d.ts` are identical, only the 48 `.map` files differ, which lose `"sourceRoot":""`; e2e not run;
  47004a8, npm still 0.1.15).
- No new alert, issue or outside PR. Failed workflows since the last run: twitter-openapi's Dependabot security update for
  soupsieve after the #163 merge (`security_update_not_possible` kind). Parents of the open alerts unchanged (webdav 5.12.1
  still pins minimatch 11.0.3, the rest as on 12-25).
- Still due, not opened by this run (the relay's PR `test` logs in three times): the relay / mcp version bump so that #53
  (hono 4.13.26) reaches npm and the image, optionally with the domutils 4.1.2 lockfile fix. Open: `BasicLimitedActionPrompt`.

## State (2026-12-26)
- Daily run of 2026-12-26, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  0b86869). Account: none.
- Nightly of 12-26 (51861568040, 23:04 UTC on 12-25, 53064c8): green, 131 `Try:` lines.
- Merged as delegated: TwitterInternalAPIDocument #1185 (Update Document, head 43b7009; e87d37e, `develop` stays),
  `tiad_check.py` against 81fb1f1: no anomaly; only `MetaData.json` (serverDate, xchat embed fetch time) changed, so
  operations, queryIds, switches and strings are unchanged for the web client and X Pro. #1186 (Dependabot ruff 0.17.8,
  uv.lock only; local check on master and on the PR merged with master: `uv sync --frozen`, `gen_md_graphql` reproduces
  `GraphQL.md`, `ruff check` 82 as on master; 7d2d8fc, branch deleted).
- No new alert, issue, outside PR or failed workflow since the last run. Parents of the open alerts unchanged (webdav 5.12.1
  still pins minimatch 11.0.3, the rest as on 12-25).
- Still due, not opened by this run (the relay's PR `test` logs in three times): the relay / mcp version bump so that #53
  (hono 4.13.26) reaches npm and the image, optionally with the domutils 4.1.2 lockfile fix. Open: `BasicLimitedActionPrompt`.

## State (2026-12-25)
- Daily run of 2026-12-25, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  2085006). Account: none.
- Nightly of 12-25 (51683305274, 23:05 UTC on 12-24, 53064c8): green, 131 `Try:` lines.
- Merged as delegated: TwitterInternalAPIDocument #1184 (Update Document, head 81fb1f1; b052d1a, `develop` stays),
  `tiad_check.py` against 2fb1d61: no anomaly. Web client: operations, queryIds, switches and strings unchanged. X Pro only:
  switch `complat_grok_bot_offer_ocf_landing_enabled` added (default false, the account's true),
  `web_home_sidebar_grok_bot_card_arm` default `work` -> `chat`, `payments_assets_currency_icon_variant` removed again.
- New alerts: twitter-openapi-docs #195 axios GHSA-26pv-57r2-4g6r (fix 1.22.0; 1.4.0 under the swagger-ui-react 4 tree, like
  the 29 axios alerts already open there; the repo is left as it is), left open. private_bot #228 / #229 as on 12-24.
- Parents of the open alerts unchanged (webdav 5.12.1 still pins minimatch 11.0.3; cheerio 1.2.0, css-select 7.0.0,
  htmlparser2 12.0.0, node-html-parser 9.0.23, the rest as on 12-23). Failed workflows since the last run: Dependabot security
  updates for twitter-openapi-docs (axios) and private_bot, both `security_update_not_possible`.
- No new issue or outside PR, no Dependabot PR. Still due, not opened by this run (the relay's PR `test` logs in three
  times): the relay / mcp version bump so that #53 (hono 4.13.26) reaches npm and the image, optionally with the domutils
  4.1.2 lockfile fix. Open: `BasicLimitedActionPrompt`.

## State (2026-12-24)
- Daily run of 2026-12-24, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  c08349b). Account: none besides latest-user-agent's local `collect` (browsers, no X account).
- Nightly of 12-24 (51459668774, 23:04 UTC on 12-23, 53064c8): green, 131 `Try:` lines, `TweetEditHistory` among them, so
  #162's strict run that 12-23 left due is done by the nightly.
- Merged as delegated: TwitterInternalAPIDocument #1183 (Update Document, head 2fb1d61; 704b7f6, `develop` stays),
  `tiad_check.py` against 1fbc344: no anomaly. Web client and X Pro: new operation `brandPartnerPickerQuery`, 10 queryIds
  changed (businessInsights*, userHoverCard*, composerQuotedTweet, createTweetNoteTweet, composeOpenings*, quotePostPreview).
  Switches: `complat_grok_bot_offer_*` (template `christmas_2026`, the account's `campaign_ui_enabled` true, two benefit ids),
  `complat_offer_aware_opening_tier_enabled`, `search_latest_tab_sort_{dropdown_enabled,default_relevant,persist_selection}`
  (all false), `web_home_sidebar_grok_bot_card_{enabled,arm}` (false, `work`); Black Friday's sidebar switch removed; X Pro also
  `payments_assets_currency_icon_variant`. Strings: Grok Bot as "your own super smart employee", free trials ("Try free for
  {count} day/week/month/year", "Offer ends {date}"), sample tasks ("Book dinner for 2 at 7pm", "Gmail connected", "Saved you
  {amount} on flights", "Summarized 48 unread emails"); the holiday-shopping Grok Bot strings removed.
  latest-user-agent #10 (Dependabot hono 4.13.26, alert #23; no PR checks: frozen install, `tsc`, `collect` 18 keys on the
  head; 39bb8c9), alert fixed.
- Own bump private_bot #31 (webdav `^5.12.1`, due from 12-23; `pnpm build`, `pnpm test --run` 5/5, `pnpm lint`; merged
  6b09d15, branch deleted; Docker image built, not deployed by us). 5.12.1's guard throws only for paths that leave the base URL (`..`); storage builds `basePath/<path>`.
  Alert #211 fixed, but webdav pins minimatch 11.0.3, which opened #228 (GHSA-cf2h-pxjq-68xw, high, fix 11.0.7) and #229
  (GHSA-hqmv-qgp3-jx75, fix 11.0.8); #214 stays. private_bot's source does not use minimatch or webdav's glob option. Open
  until webdav moves its pin. Not verified: an upload to the real WebDAV server.
- New alerts of 12-23: domutils GHSA x6 in twitter_api_safe_relay #133-#138 and private_bot #222-#227 (fix 4.1.0). Relay:
  4.0.2 under css-select 7.0.0 (`^4.0.2`, reaches 4.1.2; lockfile-only, not opened for the reason of #122) and 3.2.2 under
  linkedom 0.18.15 -> htmlparser2 `^10.1.0` (`domutils ^3.2.2`; htmlparser2 12 has `^4`). private_bot: 3.2.2 under cheerio
  1.2.0 (`^3.2.2`), cheerio-select 2.1.0 -> css-select 5, htmlparser2 10; 4.1.2 already elsewhere. Left open.
- Parents of the open alerts unchanged, except node-html-parser 9.0.23 (still `css-select ^7.0.0`). Failed workflows since
  the last run: the known `security_update_not_possible` kind (twitter_openapi_python soupsieve, twitter-openapi-docs x10,
  private_bot x2) and twitter-snap's publish / Docker of #149, cancelled by hand on 12-23.
- No new issue or outside PR. Due, not opened by this run (the relay's PR `test` logs in three times): the relay / mcp version
  bump so that #53 (hono 4.13.26) reaches npm and the image; it could carry the domutils 4.1.2 lockfile fix. Open:
  `BasicLimitedActionPrompt`.

## State (2026-12-23)
- Daily run of 2026-12-23, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  5c167c0). Account: the eight tests of twitter-snap-api #37 once (renders with the cookie), the relay's `test` of the #53 merge, one `UserByScreenName`.
- Nightly of 12-23 (51193381458, 23:04 UTC on 12-22, 5871d41, the first one after #161): green, 130 `Try:` lines.
- Merged as delegated: TwitterInternalAPIDocument #1182 (Update Document, head 1fbc344; c82dbb1, `develop` stays),
  `tiad_check.py` against 714c63c: no anomaly. Web client: operations and queryIds unchanged; default of
  `payments_web_advanced` false -> true (the account's value was already true); string "You marked media in this post as
  sensitive." added, "Confirm before posting" removed. X Pro got what the web client got from 12-19 to 12-22: five operations (`brandPartnerReview*`, `ContentYouSeeLicensedGambling*`), 15 queryIds, switches
  and strings of the licensed-gambling setting and the attestation.
  twitter-openapi-docs #6 (vite 6.4.6; no PR checks: `pnpm build` on main and on the head both pass; bc8b976; the committed
  `docs/` build is not rebuilt, as before). twitter_api_safe_relay #53 (hono 4.13.26, alert #132; `test` green on the PR):
  merged at 06:00 UTC, an hour after the PR's own `test` (1f6fe06; `test`, Docker and publish green), alert fixed; one
  `UserByScreenName` afterwards: no lock.
- New alerts: twitter-snap-api #138 hono < 4.13.26 (direct `^4.13.16`, no Dependabot PR came): own bump twitter-snap-api #37
  (frozen install, `pnpm build`, `pnpm test:run` 8/8 with the cookie; dc3049c, branch deleted), alert fixed. private_bot #221
  parse5 GHSA-wp8c-jm64-5g84 (high, fix 8.1.1; 7.3.0 under cheerio 1.2.0 `^7.3.0`, cheerio unchanged): left open.
- webdav 5.12.1 (12-22 20:18 UTC, "Guard requests against base-path traversal") pins minimatch 11.0.3, which fixes
  private_bot #211 (not #214, fix 11.0.8). It is held back by pnpm's release age until 12-23 20:18 UTC, and `pnpm update`
  picks 5.12.0, which npm marks deprecated ("contains critical vulnerabilities: please upgrade to at least 5.12.1"). Due next
  run: own bump private_bot webdav `^5.12.1`. Whether 5.11.0 (private_bot's) has the traversal is not checked; no advisory listed.
- Parents of the open alerts otherwise unchanged (satori 0.67.1, puppeteer 26.3.0, `@modelcontextprotocol/sdk` 1.32.3, wxt
  0.21.5, linkedom 0.18.15, css-select 7.0.0, rimraf 6.1.6, node-html-parser 9.0.22, cheerio 1.2.0, `@hono/vite-dev-server`
  0.26.1). Failed workflows since the last run: twitter-snap `tests` on master 16:51 UTC (the next push, 17:03, green),
  relay `test` on #52's branch (closed), Dependabot security updates for private_bot (css-what / minimatch / parse5) and
  twitter_openapi_python (soupsieve), the known `security_update_not_possible` kind.
- No new issue or outside PR; release chain current at that time (twitter-snap 0.4.5, TS 0.1.14 / generated 0.1.12, generater 0.0.8,
  extract-browser 0.0.4 everywhere). Open: `BasicLimitedActionPrompt`.

## State (2026-12-23, by hand)
- Issue sweep of twitter-openapi on the maintainer's word: #131 closed (in the spec since 74c5aea); #33 closed by the merge of #162
  (`TweetEditHistory`; 53064c8; 7 answers clean, no strict run yet, due on a day with budget). GetUserClaims, syndication
  `tweet-result` and `device_follow` left out on purpose. Recording: `recordings/edit_history_2026-12-23`.
- "#16 はLGTM": merged twitter-snap-discord #16 (9500908: `/snap` options `theme` / `translate` / `thread`; image built, bot not run by us).
- "3件LGTM": merged twitter-snap #145 (pixiv colors in the dark themes), #146 (pixiv captions, swapped icons), #147 (one baseline for Latin and
  Japanese text) = 950dde9.
- Release of the whole chain ("全パッケージをリリースして順番気をつけてね"), all published: Python #95 (0.1.14 / generated 0.1.12), TS #196
  (0.1.15 / generated 0.1.13), lockfile #197, all on spec 53064c8; `get_tweet_edit_history` / `getTweetEditHistory` return every version
  flat, never edited = empty (one e2e each, plus `tweet_detail`; no full suite). twitter-snap 0.4.6: #149 was merged first and its
  publish run cancelled, because the maintainer wants a release only after the dependencies are updated; #150 (every dependency)
  released it. Old and new rendered 12 PNGs and 4 mp4s identically (8 posts, 2 themes), 58 tests; npm's 0.4.6 renders. twitter-snap-api #38
  (8/8 with the cookie) and private_bot #27 (bot not run): images built, not deployed by us.
- Images checked before the maintainer's deployment: all current, except twitter_api_safe_relay. Its `docker.yml` and `publish.yml` push only a
  version that is not published yet, so #53 (hono 4.13.26) is in neither the relay 0.4.4 image nor npm: a version bump of relay and mcp is due,
  not on 12-23 (one relay merge per day, #53 was it).
- Left behind on purpose: hono 5. twitter-snap: the dev server renders with 5.0.4, but `@hono/node-server` 1.x under `@hono/vite-dev-server`
  0.26.1 declares `^4` (unmet peer); the maintainer wants no override and keeps 4 until the parent moves to node-server 2.x. twitter-snap-api
  is on 5.0.4 (#39, no override; 8/8 tests, the started server renders); webdav in private_bot (5.12.1, see above). twitter_openapi_python alerts #29 to #31 (soupsieve) open, not looked into.
- "2件LGTM" (12-23): merged private_bot #28 (Discord GIF attachments as a still image and stickers in the LINE card, `sharp`) and #29 (dark
  card) = 676b244. twitter-snap-api #40 (dark theme by default) closed on the maintainer's word. GIFs of Discord's GIF picker are URLs and
  stay links, Lottie stickers are their name; both offered. The Discord test webhook is deleted. Two merges seconds apart build in parallel
  and the older one can end up as `latest` (it did here; the newer run was rerun): wait for the build between merges.
- private_bot #29 made the card unreadable in LINE (light text on white, the body ignores its background). Fix: #30 (a box behind the content,
  also lower), LGTM'd after a look at its cards in LINE, merged (cc51060), image built; not deployed by us. A 1px white line stays on the round corners. `くま` counts 3 members now
  (probably Downloader).
- private_bot: unsend, notify on reply and edits declined ("チャット周りは要らないかなぁ").
- twitter_api_safe_relay #52 (outside) and issue #49 closed, each with a comment, on the maintainer's explicit word for these two. The
  `require.d` of the logged-in `/home` (one GET) handles array definitions; with it in place of the PR's mock (direct-value marker
  `0` instead of `undefined`) the PR's five tests pass on inject 0.2.2, and four fail on 0.2.1 with the error of #49.
  Not checked on the reporter's machine.
- "3件LGTM": merged generater #3 (40db457: publish workflow, 0.0.8, on npm with provenance), extract-browser #8 (efd9d49: the same
  workflow; its OIDC exchange has not run yet, 0.0.3 is still the version) and twitter-snap #142 (748fe0c, 0.4.4 on npm).
- Merged as delegated: extract-browser #9 (Dependabot, semver) and #10 (91fbff9: generater 0.0.8, node-html-parser 9, puppeteer 26,
  `@types/node`): no open alert left there. Logged-in `x.com/home`, one run each before and after: same results, `initKeyConverter`
  works, `initIdConverter` throws in both.
- "いらないわ、残り全部LGTM": merged and on npm with provenance: twitter-openapi-typescript #195 (86ebcf4, 0.1.14), extract-browser #11
  (4cb11b0, 0.0.4, `initIdConverter` works again), twitter-snap #143 (d706d57, 0.4.5: reasons for unreadable posts, a session per
  `translate` language). generater #4 (d00287f: daily and PR check against the web client, no account; 21:30 UTC). twitter-snap-api #36
  (74359c0: `theme` / `translate` / `thread`, twitter-snap 0.4.5; image built).
- Merged as delegated afterwards: twitter-snap #144 (347c1e3, TS client 0.1.14), private_bot #18 (0c148af), pair-dict #9 (7cf2421,
  extract-browser 0.0.4, puppeteer 26; a dispatched run passed). pair-dict's scheduled run of 12-22 16:08 UTC failed on
  a GitHub error at the push (`fatal error in commit_refs_rules`), one of 60.
- Feedback API: `postTimelineFeedback` is in the spec (74c5aea) and in both wrappers. `live_pipeline/update_subscriptions`: decided against.
- "全部LGTM" (cards and replies): merged return-line-notify #3 (`flexMessage` field) and private_bot #22 (Discord -> LINE as cards), #23 (LINE
  replies as a reply line), #24 (LINE files attached on Discord), #25 (replies to our own messages through the send time in the LINE id),
  #26 (messages stored as JSON, Discord ids) = 71c2c85; all images built. Not run by us: the maintainer deploys, return-line-notify first
  (an older one drops the cards with `200`). private_bot #20 (superseded by #22) closed unmerged on the maintainer's word. Offered:
  notifying the person replied to, snap results, deleting old rows.
- "全部LGTM" (LINE): merged private_bot #19 (76bcc64) and #21 (0945f86, SQLite through Drizzle, image built), home-server-compose #11 (a0856d6,
  its volume), line-works-sdk #1 (46e9831, tag v3.11), and as my own bump return-line-notify #2 (SDK v3.11). private_bot #20 (Discord images to
  LINE as images) has the LGTM and is merged once the maintainer says that the new return-line-notify runs on the server.
- Open: whether the official bot's webhook delivers the LINE WORKS account's messages. If a reply to one shows `不明なメッセージ` on Discord after
  the deployment, it does not, and the quoted text has to come from the LINE WORKS history (endpoint in return-line-notify, not built).
- A LINE quote from Discord is only possible through the official bot (push quota, other sender name); through LINE WORKS it failed in
  seven variants. The text form stays.
- Known, not fixed: twitter-snap's `RenderMakeItAQuote` text overlaps at widths of 1200 and up (650 is fine).
- Other packages not on OIDC, left as they are: npm vercel-og-win-patched, cspell-dict-yaju, yaju, @fa0311/pencli (`NPM_TOKEN`); PyPI
  tkinter-colored-logging-handlers, windows-pathlib; pub.dev twitter_openapi_dart (+ generated), dart_oneof_utils, rangex, tqdm.
- Account: four page loads of `x.com/home`, about 20 `TweetResultByRestId` / `TweetDetail` GETs, about 25 renders; no lock afterwards.

## State (2026-12-22, by hand)
- Later ("全部LGTM、relayのリリースもまとめて出して"): merged twitter_openapi_python #94, twitter-openapi-typescript #192, its lockfile
  follow-up #194, generater #1 and #2; twitter-tid-deobf-fork #14 closed. On npm / PyPI: TS 0.1.13 (generated 0.1.12), Python
  0.1.13 (generated 0.1.11).
- twitter_api_safe_relay #51 merged at 21:20 JST (ecd4d90; `test`, Docker and publish green, no lock before it): on npm inject /
  request / wxt 0.2.2, relay 0.4.4, mcp 0.4.3; the published inject has main's `setup.js`; no open alert left. Issue #49 is
  open, nothing written there, its error was not reproduced.
- twitter-snap #141 merged (551c4e9; clients 0.1.13); its release is in the state of 12-23.
- Asked "anything to maintain?". Found while comparing node-html-parser 7 and 9 in x-client-transaction-id-generater: its
  `createSession` gives wrong animation keys (0 of 5 against the hash input of the real web client on logged-out
  `x.com/i/jf/`) or throws. Causes: hard-coded byte indices out of date, colors always `ff`, the frame selector matching two
  more elements on the logged-out page. generater #1 (8ce17aa) fixes it (20/20 with parser 9, 6/6 with 7.1.0), #2 (df64b48)
  is node-html-parser 9 (css-what alerts #1-#3; the same chain in the TS wrapper, twitter-snap, -api, private_bot and
  extract-browser needs a generater release first, by hand: no publish workflow). The TS wrapper imports only
  `generateTransactionId`, which is unaffected. Not verified: the logged-in page's key against the web client.
- Account: one GET of `https://x.com` with the cookies, one `UserByScreenName`, the relay's `test` twice, besides the e2e tests below.
- twitter-openapi #161 merged (5871d41), both clients regenerated from it.
- E2e: BroadcastQuery and TweetResultByRestId, once in each client.

## State (2026-12-22)
- Daily run of 2026-12-22, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  dd753ac). Account: none spent by this run.
- Nightly of 12-22 (50921080762, 23:04 UTC on 12-21, d264e2f): 130 `Try:` lines, 129 match lines all 1.0, failed only on
  the point of 12-21 (`Self UserTweets`, fifth id, `TweetPreviewDisplayTweet.reply_to_results`, contents
  `{rest_id: 2134506473380315147}`), which #161 (unmerged) addresses. No new GET: the failure is the same object as on 12-21.
- Merged as delegated: TwitterInternalAPIDocument #1181 (Update Document, head 714c63c; 8a1882a, `develop` stays),
  `tiad_check.py` against 04b6f59: no anomaly. Web client: operations 942 unchanged, queryId changed for `CreateTweet` and
  `CreateNoteTweet`. New switches `composer_ncii_attestation_enabled` (false) and
  `xchat_dm_media_upload_parallelism_good` / `_great` (3 / 5); the account's `payments_web_advanced` false -> true (web and
  X Pro). English strings: the "Boost" -> "Promote" rename of 12-21 is reverted (Boost your posts with X Premium, Boost
  Analytics, ..., ja present again), and a composer confirmation for media that may contain nudity or sexual content was
  added ("I affirm under penalty of perjury ...", everyone shown consented / was 18 or older; no ja yet). X Pro: switches only.
- New alert twitter_api_safe_relay #131 glob GHSA-c6wh-w8c3-cv3g (medium, `>= 14.0.0 < 14.0.6`; 14.0.3 under rimraf 6.1.4
  `^14.0.3`, which reaches 14.0.9): lockfile-only, not opened for the reason of #122 (the relay's `test` logs in). Parents of
  the open alerts unchanged (satori 0.67.1, puppeteer 26.3.0, `@modelcontextprotocol/sdk` 1.32.3, wxt 0.21.5, linkedom
  0.18.15, css-select 7.0.0, rimraf 6.1.6, node-html-parser 9.0.22, cheerio 1.2.0, webdav 5.12.0, `@hono/vite-dev-server`
  0.26.1). Failed workflows besides the nightly: the relay's Dependabot security update (`security_update_not_possible` kind).
- No open Dependabot PR, no new issue or outside PR. Waiting for review: twitter-openapi #161, twitter_openapi_python #94,
  twitter-openapi-typescript #192 ("regenerated LGTM"); twitter-tid-deobf-fork #14 (outside); twitter_api_safe_relay #49
  (issue) still open. `BasicLimitedActionPrompt` (12-21) stays open.

## State (2026-12-21)
- Daily run of 2026-12-21, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  d664c3c). Account: five single GETs (UserTweets ×4 for the diagnosis below, two of them repeats of page 1 by a broken
  cursor extraction; HomeTimeline ×1) and one strict run; no lock.
- Nightly of 12-21 (50709795385, 01:47 UTC, d264e2f, the first one after #158/#159): 130 `Try:` lines. `ExplorePage`,
  `NotificationsTimeline` and `useStoryTopicQuery` pass. It failed on one point only: `Self UserTweets` (the fifth id of the list) `Not
  defined: TweetPreviewDisplayTweet.reply_to_results`. GETs afterwards (`recordings/nightly_2026-12-21/`): the
  sample has two subscriber-only previews. The one that is a reply carries `reply_to_results: {rest_id}` (the id of the
  other preview); the non-reply one and the single preview on page 2 do not. The only other `TweetPreviewDisplay` in
  the recordings since 12-04 (1869983867521904840) is no reply. The web client's Relay queries select
  `reply_to_results` on `TweetPreviewDisplay`'s `TweetPreview` in the builds of TIAD 3612285 and 04b6f59. Whether the legacy answer
  always had it on reply previews cannot be told: no reply preview was recorded before. Typed as optional in
  twitter-openapi #161 (ec71fbb, `build` green); offline: strict caches 12-12/15/17/18 and today's GETs clean.
- Strict run on ec71fbb (`recordings/strict_2026-12-21/`, log + cache): 130 calls, 129 match lines all 1.0, one
  failure: `HomeTimeline` page 2, a limited-action `prompt` with `__typename` `BasicLimitedActionPrompt` and no `cta_type`.
  The harness does not cache a response that fails to deserialize. A GET with the same cursor right after it has only
  `CtaLimitedActionPrompt` and is clean. The web client's scripts (old and new build) know `BasicLimitedActionPrompt` with
  `headline` and `subtext`. No recording of one exists, so nothing is typed; cause and shape stay open.
- Merged as delegated: TwitterInternalAPIDocument #1180 (Update Document, head 04b6f59; e33fb1c, `develop` stays).
  `tiad_check.py` against 3612285: no anomaly. Web client: operations 939 -> 942 (`brandPartnerReviewApproveMutation`,
  `brandPartnerReviewDenyMutation`, `brandPartnerReviewApproveCreatorMutation`). queryId changed for 9 operations (compose
  openings draft/scheduled lists, `quotePostPreviewQuery`, three businessInsights queries, `ArticleByTweetId`,
  `composerQuotedTweetQuery`, `electionChamberOverviewsQuery`); switches unchanged. In the English strings, "Boost" was renamed to
  "Promote" throughout (Promote your posts with X Premium, Promotion Analytics, ...); for most of the new strings, ja is
  not there yet. twitter-snap #139 (`@hono/node-server` 1.19.20, lock only, `unit-tests` green; 12b6461); alert #224 stays open, its fix is
  2.1.3 and `@hono/vite-dev-server` 0.26.1 is unchanged.
- No new alert, issue or outside PR. Parents of the open alerts unchanged, except rimraf 6.1.6 (glob `^15.0.9`; the
  minimatch alerts are on 5.1.9 / 9.0.9, not under rimraf). Failed workflows: only the nightly.
- Waiting for review: twitter-openapi #161 (new), twitter_openapi_python #94, twitter-openapi-typescript #192
  ("regenerated LGTM"); twitter-tid-deobf-fork #14 (outside); twitter_api_safe_relay #49 (issue) still open.

## State (2026-12-20)
- Daily run of 2026-12-20, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  80b3fba). Account: none spent by this run (the day's two nightlies are in the by-hand point below; the renders were guest).
- Nightly: the day's runs are the ones of the point below; #159 is merged since, so the next nightly is the first on 0325e00.
- Merged as delegated: twitter-openapi #160 (pyyaml 6.0.5, tqdm, ruff, urllib3; `build` green; d264e2f),
  twitter-snap #138 (dev-deps incl. biome 2.6.11, vite 8.4.4, hono 4.13.27, rimraf 6.1.5; `tests` green; e71913a) and
  #137 (`@oclif/core` 5.1.18, plugin-help, plugin-plugins, satori 0.64.3 -> 0.66.1; `tests` green after Dependabot's rebase
  on #138; 979d631), twitter-openapi-typescript #193 (biome 2.6.11, `@types/node`; lock only; `npm ci`, build, lint 2 errors /
  5 warnings / 1 info as on master; 1121b24), TwitterInternalAPIDocument #1179 (Update Document, head 3612285; 9322ab4,
  `develop` stays), `tiad_check.py` against b68a36e: no anomaly, only `serverDate` / `xchatEmbedBuildFetchedAt` changed.
- satori 0.66.1 visual pass for #137 (REFERENCE, "twitter-snap"): built 4e7f9ac (satori 0.64.3) and #137's head ac68cd1
  side by side, rendered as guest the five posts of `tools/og_compare/urls.txt` and SpaceX 1786759044948189202,
  2112637394654822514, teslajapan 2113567187046993971, 1770222178279252062, two themes each: all 14 PNGs byte-identical,
  the decoded video streams of the four mp4s identical. The `<svg>` heights were not compared, so whether 0.66 still leaves
  the fractional height of 0.64 (and its pink row) is not checked beyond these outputs being equal.
- New alert twitter-snap #244 semver GHSA-rfgr-cjwv-66j6 (7.8.5 under oclif; ranges `^7.3.5`, `^7.8.1`, `^7.8.5`): own
  lockfile-only bump twitter-snap #140 (semver 7.8.6; build locally, `tests` green; 5964544, branch deleted), alert fixed.
- Failed workflows since the last run besides the nightlies: Dependabot's security updates for soupsieve (twitter-openapi)
  and css-what / fflate / minimatch / `@hono/node-server` (twitter-snap), the known `security_update_not_possible` ones.
  Parents of the open alerts unchanged (satori 0.67.1, puppeteer 26.3.0, `@modelcontextprotocol/sdk` 1.32.3, wxt 0.21.5,
  linkedom 0.18.15, css-select 7.0.0, rimraf 6.1.5, node-html-parser 9.0.22, cheerio 1.2.0, webdav 5.12.0,
  `@hono/vite-dev-server` 0.26.1).
- No new issue or outside PR. Waiting for review: twitter_openapi_python #94, twitter-openapi-typescript #192 ("regenerated
  LGTM", both still `clean` after #193); twitter-tid-deobf-fork #14 (outside); twitter_api_safe_relay #49 (issue) still open.
  twitter-snap master moved by deps only; its release waits for the TS client.

## State (2026-12-20, by hand)
- The maintainer reported production down and asked for the nightly. Nightly of 12-20 (50566046195, 54afd4c): 128 `Try:`,
  all requests 200, failed on `useStoryTopicQuery` (`AiTrendCore.hook` null, as before, cause unknown) and the two fields of
  #159. Dispatched rerun (50570155901, 54afd4c): 128 `Try:`, 126 match lines all 1.0, failed only on the two fields of #159.
- twitter-snap-api main da859bf (the deployed commit) run locally with the workspace `cookie.json`: `/health`,
  `/twitter/1349129669258448897` and `/pixiv/124498022` answered 200 with images. The production host was not reachable
  from here (no Docker either); what is down there is unknown, asked the maintainer for the service and the error text.
- Account: two nightlies, one snap-api render of one post.
- LGTM for the five PRs waiting for review. Merged: twitter-openapi #159 (4fbc931), #158 (0325e00; `dist/` rebuilt from
  the merged sources is identical), twitter-secrets #3 (82b8468). Offline on 0325e00's Python client: strict caches 12-12
  122/122, 12-15 119/119, 12-17 122/122, 12-18 123/123; `ExplorePage` x4, `useStoryTopicQuery`, `NotificationsTimeline`
  and both `BroadcastQuery` controls match 1.0 (`recordings/validate_args.json` is gone; pass `<file>=<Model>` by hand).
- python #94 and TS #192 regenerated from 0325e00 (python a99c2e2, TS b63fc08; generator 7.26.0, TS `package.json` kept
  as committed because `replace.py` rewrites it). Single e2e: BroadcastQuery and TweetResultByRestId pass in both. They
  changed after the LGTM, so they wait for "regenerated LGTM"; the TS wrapper lock follows after npm publishes.

## State (2026-12-19)
- Daily run of 2026-12-19, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  294ca0c). Account: none spent by this run (no GET, no strict run). Playwright was missing from the workspace venv again
  and was reinstalled with bootstrap's line.
- Nightly of 12-19 (50427927905, 01:51 UTC, 54afd4c): 128 `Try:` lines, two stack traces, exactly the two fields that
  twitter-openapi #159 types: `ExplorePage` `EventSummaryPromotedMetadata.adMetadataContainer` (`None`) and
  `NotificationsTimeline` `Not defined: FeedbackAction.encodedFeedbackRequest` (again on a `MagicRecFirstDegreeTweetRecent`
  "See less often" action). No new cause; nothing typed. #159 still waits for review.
- Merged as delegated: TwitterInternalAPIDocument #1177 (tqdm 4.70.2, e752c69) and #1178 (ruff 0.17.7, c4e1af6), uv.lock
  only, local check on master + each PR (`uv sync --frozen`, `gen_md_graphql` reproduces `GraphQL.md`, `ruff check` clean
  as on master); #1176 (Update Document, head b68a36e; master 4be6462, `develop` stays), `tiad_check.py` against 75b578d:
  no anomaly. Web client: operations 937 -> 939 (`ContentYouSeeLicensedGambling{Query,Mutation}`), no queryId changed;
  new switches `settings_licensed_gambling_content_enabled` (default and the account: false) and
  `xchat_ckce_signature_version_floor` (now also in the defaults); defaults changed:
  `rweb_client_transaction_id_enabled` false -> true, `live_broadcast_captions_notice_once_enabled` false -> true,
  `xchat_send_contents_encryption_version` 0 -> 1; two new strings, "Allow licensed gambling content" and "See posts and
  ads from licensed gambling companies. When this is off, you won’t see their ads, and their posts only appear if you
  follow them." X Pro unchanged.
- No new alert since 12-17. Parents: satori 0.67.1 (0.67.0 yesterday; adopting it needs REFERENCE's visual pass), puppeteer
  26.3.0, `@modelcontextprotocol/sdk` 1.32.3 (cross-spawn `^7.0.5`), wxt 0.21.5, linkedom 0.18.15, css-select 7.0.0
  (css-what `^8.0.0`), rimraf 6.1.5, node-html-parser 9.0.22, cheerio 1.2.0, webdav 5.12.0, `@hono/vite-dev-server` 0.26.1.
  The relay's lockfile-only fixes (#122 .. #130) stay unopened for the reason of #122.
- No new issue or outside PR in the family; no failed workflow since the last run besides the nightly. Waiting for review:
  twitter-openapi #159, #158 (stale queryIds), twitter_openapi_python #94, twitter-openapi-typescript #192, twitter-secrets
  #3; twitter-tid-deobf-fork #14 (outside); twitter_api_safe_relay #49 (issue, unreleased fix) still open.

## State (2026-12-18)
- Daily run of 2026-12-18, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  b774530). Account: the strict run below (the day's) and the twitter-snap-api test (six renders) for #35; no lock.
- Nightly of 12-18 (50205052983, 01:54 UTC, 54afd4c): 126 match lines all 1.0, failed on exactly the two fields that
  twitter-openapi #159 types: `ExplorePage` `EventSummaryPromotedMetadata.adMetadataContainer` (`None`) and
  `NotificationsTimeline` `Not defined: FeedbackAction.encodedFeedbackRequest`. No new cause; nothing typed.
- Strict run on #159's head 4b7d07e (client regenerated from it), log and cache in the workspace's
  `recordings/strict_2026-12-18/`: 130 match lines all 1.0, no exception. In its answers: one `NotificationsTimeline` feedback
  action has `encodedFeedbackRequest`; `ExplorePage`'s one promoted trend has no `adMetadataContainer` (keys
  `advertiser_results disclosureType impressionId impressionString promotedTrend promotedTrendDescription promotedTrendName
  promotedTrendQueryTerm`); all three `useStoryTopicQuery` items have `hook`, so the absent-`hook` path is covered only by
  the offline check of the 12-16 dump. #159 still waits for review.
- Merged as delegated: TwitterInternalAPIDocument #1175 (Update Document, head 75b578d; master 776df4a, `develop` stays),
  `tiad_check.py` against b098227: no anomaly, strings unchanged. 20 new operations in web and deck, a composer built on new
  queries: `composeQueries{VideoPrefs,AltTextPrompt,MediaByKeys,CashtagLookup,CommunityById}Query`,
  `composeOpenings{DraftList,ScheduledList}Query`, `gifPickerModalQuery`, `replyRecipientsModalUsersQuery`,
  `quotePostPreviewQuery`, `tagPeopleModalSearchQuery`, `urlCardPreviewLookupQuery`, `linkedMediaPreviewQuery`,
  `replyBoostUpsellModalQuery`, `saveDraftTweet{Create,Update}Mutation`, `deleteDraftTweetsMutation`,
  `scheduleTweet{Create,Update}Mutation`, `deleteScheduledTweetMutation`. New switches: `complat_x_premium_dec2026_discount_arm`
  (the account: `treatment_33off`), `xchat_ckce_signature_version_floor`, deck `responsive_web_jetfuel_supplementary_frame_enabled`.
  twitter-snap-api #35 (own bump semver 7.8.6 for alert #137, lock only, inside `@oclif/core` `^7.8.1`, `@oclif/plugin-plugins`
  `^7.8.5`, `npm-package-arg` `^7.3.5`; frozen install, `pnpm build`, `pnpm test:run` 6/6, no PR checks there; main da859bf,
  branch deleted).
- New alerts: twitter-snap-api #137 (above); twitter_api_safe_relay #128 cross-spawn GHSA-ghv9-86vm-4v8m (7.0.6 under
  `@modelcontextprotocol/sdk` `^7.0.5`), #129 glob GHSA-c6wh-w8c3-cv3g (14.0.3 under rimraf 6.1.4), #130 css-what
  GHSA-2xp8-p559-r942 (8.0.0 under css-select 7.0.0 / linkedom 0.18.13 / wxt): the chains of #122 / #119 / #125,
  lockfile-only, not opened for the reason of #122. Parents: satori 0.67.0, puppeteer 26.3.0, `@modelcontextprotocol/sdk`
  1.32.3 (cross-spawn still `^7.0.5`), wxt 0.21.5 (linkedom `^0.18.12`); node-html-parser, rimraf, linkedom, cheerio,
  webdav, `@hono/vite-dev-server` unchanged.
- No new issue or outside PR, no Dependabot PR. Waiting for review: twitter-openapi #159, #158 (stale queryIds),
  twitter_openapi_python #94, twitter-openapi-typescript #192, twitter-secrets #3; twitter-tid-deobf-fork #14 (outside);
  twitter_api_safe_relay #49 (issue, unreleased fix) still open.

## State (2026-12-17)

- Daily run of 2026-12-17, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, at `main`
  eefc0ce). Account: the strict run on the branch below (the day's), one `NotificationsTimeline` GET, the twitter-snap-api
  test (six renders) for Dependabot #34 and the relay's `test` after merging #50 (passed, no lock). Playwright was missing from
  the workspace venv and was reinstalled with bootstrap's line.
- Nightlies: the one of 12-16 started only at 10:03 UTC (49770558757, 54afd4c) and failed on `ExplorePage`
  `adMetadataContainer` alone (`hook` passed); the one of 12-17 (49963683841, 02:58 UTC) passed, 130 calls.
- Strict run on `fix/nightly-2026-12-16` (e08b345), log and cache in the workspace's `recordings/strict_2026-12-17/`: 129
  calls, every match line 1.0, one failure: `NotificationsTimeline` `Not defined: FeedbackAction.encodedFeedbackRequest`.
  The "See less often" action of a `MagicRecFirstDegreeTweetRecent` notification has a new string key (base64 of a binary
  struct that embeds its `feedbackUrl`), every other key as before; the same notification type in the strict caches of 12-04
  and 12-12 has no such key, nor does any other operation's feedback action today. A GET after the run
  (`recordings/nightly_2026-12-17/NotificationsTimeline.1.json`) has it again. The web client's `main` script of 12-16 reads
  `encodedFeedbackRequest` from the action and hands it to its feedback request. Typed as an optional string (4b7d07e). In
  today's samples all three AiTrend objects have `hook` and no `ExplorePage` answer has a promoted trend.
  Offline on 4b7d07e's client: strict caches 12-04 123/123, 12-12 122/122, 12-15 119/119, 12-17 122/122, nightly dumps of
  12-04/12/15/16 and today's GET clean (`recordings/validate_args.json` does not exist). twitter-openapi #159 opened from the
  branch (`build-test` green), waits for review. Not done: a strict run on 4b7d07e.
- The cache of the strict run of 12-12 still sat in the spec checkout's `cache/`: moved to `recordings/strict_2026-12-12/cache`.
- Merged as delegated: twitter-snap-api #34 (vite 8.4.4, lock only; frozen install, `pnpm build`, `pnpm test:run` 6/6 with
  `cookie.json` linked into the checkout and removed after; main e970e80), twitter_api_safe_relay #50 (vite 8.3.7, CI green;
  main 754b0f2), private_bot #17 (own bump vite `^8.4.4` for alert #220, no Dependabot PR there; frozen install, build, lint,
  vitest 3/3; master bcc3dff, branch deleted), TwitterInternalAPIDocument #1174 (Update Document, head b098227; master
  4a84b85, `develop` stays). `tiad_check.py` against 37db4bd: no anomaly; operations and strings unchanged; 89 web queryIds
  changed, among them 15 of the 17 operations of #158 (all but `CreateTweet` and `BroadcastQuery`): #158 is stale again.
- New alerts: vite GHSA-p4f5-76q4-ffq7 in private_bot #220 (fixed by #17), twitter-snap-api #136 and the relay #127 (fixed by
  the merges); css-what GHSA-2xp8-p559-r942 (fixed 8.1.0) in private_bot #219, twitter-snap-api #135,
  x-client-transaction-id-extract-browser #31: the css-what chains of 12-15, no parent route. satori 0.66.1 is out (0.65.0
  before; it pins fflate 0.7.5, the fix of twitter-snap #220 / twitter-snap-api #103), adopting it needs the visual pass of
  REFERENCE. puppeteer 26.2.0; other parents unchanged.
- New issue twitter_api_safe_relay #49 (an outside user): `TypeError: Getter must be a function: getPlaceholder` with the npm
  release `twitter-api-safe-inject` 0.2.1. Its tarball has the old `require.d` wrapper (getters only); main has the fix since
  fff9d4b (2026-10-07, "support webpack array export definitions") with the same version 0.2.1 in `package.json`, so the fix
  is unreleased. Nothing written on GitHub; the release is the maintainer's decision.
- Waiting for review: twitter-openapi #159, #158 (stale queryIds), twitter_openapi_python #94, twitter-openapi-typescript #192,
  twitter-secrets #3; twitter-tid-deobf-fork #14 (outside, September) still open.

## State (2026-12-16)

- Daily run of 2026-12-16, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, fast-forwarded
  to `main` 93bff59). Account: the rerun below (the day's strict run), one `ExplorePage` and one `useStoryTopicQuery` GET;
  dumps in the workspace's `recordings/nightly_2026-12-16/`.
- At 05:00 UTC GitHub had not started the nightly of 12-16. The nightly of 12-15 (49588483149, 54afd4c = #156 merged)
  failed before any X call: `Get OpenAPI Generator` (wget exit 8 on Maven Central; the jar answered 200 at 05:00 UTC).
  Rerun with `--failed` (attempt 2): 127 match lines all 1.0, the five list operations pass, two failures as before:
  `AiTrendCore.hook` and `EventSummaryPromotedMetadata.adMetadataContainer`, both reported as `None`.
  - `useStoryTopicQuery` GET (`For You`, limit 3): items 0 and 1 (`created_at_ms` 1797393965596 / 1797394812783) have no
    `hook` key, item 2 (1797356556282) has a string; every other key equal. The strict client reports the absent key with
    the nightly's message (`input type NoneType`). First raw answer of this failure: until now absent vs `null` was unknown.
  - `ExplorePage` GET: the promoted trend is another campaign (Genshin_7, trend 120671) and has no `adMetadataContainer`
    either (12-15: PrimeVideo_JP in three GETs and the web client's answer). Only the 12-04 dump has the key.
  - Both typed optional on twitter-openapi `fix/nightly-2026-12-16` (e08b345, pushed, no PR yet). Offline on the branch's
    client: `nightly_2026-12-04` 13/13, `-12` 11/11, `-15` 3/3, `-16` 2/2, `strict_2026-12-04` 123/123,
    `strict_2026-12-15/cache` 119/119 clean. Not done: the strict run on the branch (the day's was spent on the rerun) and
    a look at how the web client treats a missing `hook` / container. Next run: strict on the branch, then the PR.
- Merged as delegated: TwitterInternalAPIDocument #1173 (Update Document, head 37db4bd; master b9686b9, `develop` stays),
  `tiad_check.py` against f885d7a: no anomaly. `usePaymentsWidgetsQuery` left (`tiad_chunks.py`: named in 0 new listed
  files, nothing hangs on an unlisted file) with switch `payments_web_core_profile_widget_enabled`; strings unchanged.
- New alert: twitter-openapi-docs #193 (semver < 5.7.3, transitive), left like that repo. puppeteer 26.2.0 is out (26.1.0
  before); the extract-browser alerts still need the major step from `^24.7.2`. Other parents unchanged.
- No new issue or outside PR in the family, no Dependabot PR. Waiting for review: twitter-openapi #158, twitter_openapi_python
  #94, twitter-openapi-typescript #192, twitter-secrets #3 (the maintainer's session of 12-15).

## State (2026-12-15)

- Later on 2026-12-15, with the maintainer ("2件LGTM"): twitter-openapi #156 (main 54afd4c, `build-test` passed) and
  twitter-tid-deobf-fork #20 (main 19dcde5; alert #24 fixed, Dependabot closed #19 itself) merged. Regenerations for #156, waiting
  for the LGTM: twitter_openapi_python #94 (generated 0.1.11, wrapper 0.1.13; the five list answers of the nightly of 12-12 fail
  with `ApiImage` on the published generated 0.1.10 and parse on the branch; e2e `test_get_list_ownerships`,
  `test_get_list_by_rest_id`) and twitter-openapi-typescript #192 (generated 0.1.12, wrapper 0.1.13; build, biome as master,
  e2e `getListOwnerships`, `getListByRestId`; the wrapper lock follows once npm has 0.1.12). Account: four single e2e tests.
- `placeholder/actions-2026-12-04` rebased onto 54afd4c (2b45e8b, pushed: no): five of its six recorded operations are stale
  again after the web client's update of 12-12 (TIAD now: `HomeLatestTimeline` OU8f68yfaJlbpTNIeZc33Q, `Favoriters`
  ZU5x5ohwYBnM5LmnN_aiVw, `ListOwnerships` 8D-dnHD-K-cvlTwACRgdGw, `ListCreationRecommendedUsers` mbKE807qmwWm9ZKWR2Ptgw,
  `ListEditRecommendedUsers` 0eEavUXZP3Wwx6HNu0WUSw; only `CreateTweet` l4hk8uVGvR-a8kzQ4nOhPA unchanged). No PR from it:
  asked of the maintainer whether to record again; the strict run of the day is still unused.
- Then ("記録やり直して良い"): `tools/record_actions.py` again, every step ok (the new unfollow step worked), after it
  `following: false` and `sweep_leftovers.py` clean; recordings in `recordings/actions_2026-12-15/`. 17 operations updated
  (twitter-openapi #158, branch `placeholder/actions-2026-12-15`; the 12-04 branch deleted). The strict run of the day on its first
  commit: 131 requests all 200, 126 match lines all 1.0, three failures: `Broadcast.periscope_user` (absent with the web
  client's new `BroadcastQuery` fvg7sWa5OCFUjGDxzybTyw, present with the old zov7jwKdTlWkL1pfblnigA on the same broadcast, every
  other key equal: typed optional in #158's second commit; the run's 119 stored answers and both BroadcastQuery answers clean
  with it), `AiTrendCore.hook` `null` and `adMetadataContainer` (as on main, causes unknown). After #158's LGTM: regenerate #94 /
  #192 from its merge (the Broadcast change touches generated code, not only the hash). Account today: four e2e tests, the
  recording session, five single GETs, one strict run.
- Daily run of 2026-12-15, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` 71307e7). The account was used for three `ExplorePage` GETs and one page view of x.com/explore in the real Chrome
  (no clicks); dumps in the workspace's `recordings/nightly_2026-12-15/` (`web_ExplorePage.json` is the web client's own
  request URL and answer).
- At 05:00 UTC GitHub had not started the nightly of 12-15. The nightly of 12-14 (49264871858, aa93060) failed in seven
  calls: the five list operations on `salient_rect` (twitter-openapi #156, not merged yet), `useStoryTopicQuery`
  `AiTrendCore.hook` `null` (as 12-04 / 12-12; cause unknown, not re-probed) and `ExplorePage`:
  `EventSummaryPromotedMetadata.adMetadataContainer` `None` (second time after 12-11). 118 match lines, all others at 1.0.
  - `ExplorePage`, reproduced: in all three GETs and in the web client's answer the page's one promoted trend has no
    `adMetadataContainer` key (absent, not `null`); its other keys are those of 12-04. All four carry the same campaign
    (one Japanese promoted trend, `disclosureType` `NoDisclosure`). The web client sent the same variables, features and
    fieldToggles as the placeholder; only its queryId differs (`Qq7NWMz91TFde7gLKI7ocA`, TIAD's current one; placeholder
    `CVExg1KY6Ec9BioRBbI8Jg`), and its answer has the same shape. The only sample with the key is the 12-04 dump (another
    campaign, the four-key container). No second campaign could be fetched, so whether X dropped the key or this campaign
    has none is unknown: not typed, no PR. Not checked: how the web client's code treats a missing container.
- Merged as delegated: twitter_openapi_python #93 (ruff 0.17.7, lock only, no PR check: `uv sync --frozen`, `uv build`,
  `ruff check` 366 errors / `format --check` 4 files as with 0.17.6 on master; f5a3494), TwitterInternalAPIDocument #1172
  (Update Document, head f885d7a; master 3dd6598, `develop` stays), `tiad_check.py` against 2705e18: no anomaly, only
  `serverDate` / `xchatEmbedBuildFetchedAt` changed; operations, switches and strings unchanged in both builds.
- New alerts, css-what GHSA-9j36-46c5-8qff / GHSA-4x64-245j-54h4 (fixed 8.1.0): twitter-snap-api #133/#134,
  x-client-transaction-id-extract-browser #29/#30 (generater 0.0.7 / 0.0.6 -> node-html-parser 7.x -> css-select 5.2.2 ->
  css-what 6.2.2: the node-html-parser 9 route asked about on 12-13), private_bot #217/#218 (the same chain and also
  cheerio 1.2.0 -> cheerio-select 2.1.0 -> css-what `^6.1.0`; cheerio 1.2.0 is the latest, so that path has no parent
  route), twitter_api_safe_relay #125/#126 (css-what 8.0.0 under css-select 7.0.0 `^8.0.0` under linkedom 0.18.13:
  lockfile-only, not opened for the reason of #122). Dependabot's runs for them fail with `security_update_not_possible`;
  for the relay it gives 8.0.0 as the latest resolvable css-what although `^8.0.0` reaches 8.1.0 (as with cross-spawn;
  why is unknown).
- Parents unchanged: node-html-parser 9.0.22, satori 0.65.0, rimraf 6.1.5, puppeteer 26.1.0, webdav 5.12.0,
  `@hono/vite-dev-server` 0.26.1, `@modelcontextprotocol/sdk` 1.32.2, linkedom 0.18.15.
- No new issue or outside PR. Waiting for review: twitter-openapi #156, twitter-tid-deobf-fork #20 (#19 left open). Still
  due, outside this run's budget: the strict run on `placeholder/actions-2026-12-04` (42fc119) and its PR.

## State (2026-12-14)

- Daily run of 2026-12-14, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` f87ee9d). The account was not used: no X GET, no strict run, no local check that logs in.
- At 05:00 UTC GitHub had not started the nightly of 12-14. The nightly of 12-13 (49095114282, aa93060, started 09:53 UTC,
  after the run of 12-13) failed only on the five list operations on `salient_rect` (`CombinedLists`, `ListByRestId`,
  `ListOwnerships`, `ListSearchTimeline`, `ListsManagementPageTimeline`; twitter-openapi #156, not merged yet): five stack
  traces, 121 match lines, all at 1.0. `useStoryTopicQuery` and `ExplorePage` passed. Nothing new to diagnose.
- Merged as delegated: TwitterInternalAPIDocument #1171 (Update Document, head 2705e18; master dffbede, `develop` stays),
  `tiad_check.py` against d2b969e: no anomaly; only `serverDate` in both `MetaData.json` and the web client's
  `xchatEmbedBuild` hash changed. Operations (918 / 934), switches and strings unchanged in both builds.
- No open Dependabot PR. The `Dependabot Updates` runs of 12-13 that failed (twitter-openapi, twitter-snap x2, the relay,
  the generater x3) report `security_update_not_possible` for the open alerts (soupsieve, css-what, cross-spawn, glob,
  minimatch). For the relay's cross-spawn Dependabot gives 7.0.6 as the latest resolvable version although
  `@modelcontextprotocol/sdk` 1.32.1 asks `^7.0.5`; why is unknown (not checked).
- New alert: twitter_api_safe_relay #124 (cross-spawn GHSA-w3gc-668g-rf8f, `>= 7.0.0 < 7.1.1`, fixed 7.1.1; created
  12-13 06:41 UTC). Same package and parent as #122 (7.0.6 under `@modelcontextprotocol/sdk` 1.32.1, `^7.0.5` reaches
  7.1.2): a lockfile-only bump would fix both, not opened for the same reason (the relay's `test` logs in).
- Parents: node-html-parser 9.0.22 (12-14), still the major step from the generater's `^7.0.1` asked about on 12-13.
  satori 0.65.0 is out (12-13 05:27 UTC; twitter-snap is on 0.64.3, no alert depends on it; not tried). rimraf 6.1.5,
  puppeteer 26.1.0, webdav 5.12.0, `@hono/vite-dev-server` 0.26.1, `@modelcontextprotocol/sdk` 1.32.2 unchanged.
- No new issue or outside PR, no other failed workflow run since 12-13. Waiting for review: twitter-openapi #156,
  twitter-tid-deobf-fork #20 (#19 left open). Still due, outside this run's budget: the strict run on
  `placeholder/actions-2026-12-04` (42fc119) and its PR.

## State (2026-12-13)

- Daily run of 2026-12-13, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` ea2f2df). The account was used only by twitter-snap's `pnpm test` in the local check of #136; no X GET of its own.
- At 05:00 UTC GitHub had not started the nightly of 12-13. The nightly of 12-12 (48972215877, e4674cf) failed with what
  12-12 lists: the five list operations on `salient_rect` (twitter-openapi #156, not merged yet) and `useStoryTopicQuery`
  `AiTrendCore.hook` `null` (third observation after 12-04 and the strict run of 12-12; cause unknown, not typed, not
  re-probed). `ExplorePage` passed. 120 match lines, all others at 1.0.
- Merged as delegated: twitter-openapi #157 (setup-uv 10.4.2, `build` green; aa93060), twitter-snap #135 (hono 4.13.24,
  `@hono/vite-build` 1.13.0, vite 8.4.2, ...; 91eaaa1) and #136 (dev-deps incl. biome 2.6.10; checked locally merged on top
  of #135: `pnpm install --frozen-lockfile`, build, typecheck, test 58/58; 4e7f9ac), twitter-openapi-typescript #191 (biome
  2.6.10, lock only, no PR check: `npm ci`, build, lint 2 errors / 5 warnings / 1 info as on master; bbee166),
  TwitterInternalAPIDocument #1170 (Update Document, head d2b969e; master 2a63469, `develop` stays), `tiad_check.py`
  against b04f6c8: no anomaly; operations, default switches and strings unchanged in both builds, only the account's
  `complat_replacement_upgrade_web_arm` went empty -> `offered`.
- New alerts: css-what GHSA-9j36-46c5-8qff, GHSA-2xp8-p559-r942, GHSA-4x64-245j-54h4 (fixed 8.1.0) in
  twitter-openapi-typescript #97-#99, twitter-snap #241-#243, x-client-transaction-id-generater #1-#3; extract-browser
  shows none (cause not checked). Chain everywhere: generater 0.0.7 -> node-html-parser 7.x (`^7.0.1`) -> css-select
  `^5.1.0` -> css-what `^6.1.0`. Not fixable inside the parents' ranges; node-html-parser 9.0.21 (css-select `^7.0.0`,
  css-what `^8.0.0`) is the parent route: a major bump in the generater, a generater release, then the TS wrapper and
  twitter-snap. Observed offline: on one logged-out x.com page (no account) node-html-parser 7.1.0 and 9.0.21 return the
  same `twitter-site-verification` content and the same six `loading-x-anim` frames / path `d` hashes for the
  generater's selectors. Not tried: the generater itself on 9.x, a transaction id against X. Asked of the maintainer.
- Parents: rimraf 6.1.5 is out (12-12 22:09 UTC, glob `^15.0.3` -> minimatch `^11.0.12`), a parent route for the relay's
  glob / minimatch alerts (#119, #123; not opened, the relay's `test` logs in, as #122). twitter-snap #227 / #239 are on
  minimatch 5.1.9 / 9.0.9 under ejs and `@hono/vite-dev-server`, not rimraf. puppeteer 26.1.0, satori 0.64.3, webdav
  5.12.0, `@hono/vite-dev-server` 0.26.1 unchanged.
- No new issue or outside PR. Waiting for review: twitter-openapi #156, twitter-tid-deobf-fork #20 (#19 left open). Still
  due, outside this run's budget: the strict run on `placeholder/actions-2026-12-04` (42fc119) and its PR.

## State (2026-12-12)

- Daily run of 2026-12-12, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` a605424). No run of 12-11 is in this file. The account was used for diagnostic single GETs (13) and one strict run.
- At 05:00 UTC GitHub had not started the nightly of 12-12. The nightlies of 12-10 (48530861567) and 12-11 (48777275569),
  both on e4674cf, failed; 12-09 had passed on the same commit. Dumps of today's GETs in the workspace's
  `recordings/nightly_2026-12-12/`.
  - Five list operations (`CombinedLists`, `ListByRestId`, `ListOwnerships`, `ListSearchTimeline`,
    `ListsManagementPageTimeline`), both nights: `salient_rect` missing. Reproduced: `default_banner_media_results`, `{}` in
    all 64 lists of the strict cache of 12-04, is now an `ApiMedia` whose `ApiImage` has no `salient_rect` (43 of 43; the
    same image in `default_banner_media.media_info` has it); the 8 `custom_banner_media_results` (control) have it.
    `ListByRestId` and `ListSearchTimeline` fail too although their web-client queryIds did not change. twitter-openapi
    #156 (`salient_rect` optional in `ApiImage`): today's dumps 9/9 clean with the branch, the stored 12-04 answers
    123/123 and 13/13; one strict run on the branch: 130 calls, 129 at 1.0, all 200. Not done: the real web client.
    Waits for the LGTM, then one wrapper release for its spec hash.
  - `ExplorePage` (12-11 only): `EventSummaryPromotedMetadata.adMetadataContainer` `None` on a promoted trend. Not
    reproduced: three GETs, `ExploreSidebar` and the strict run had no promoted trend; the nightly's answer is not stored,
    absent vs `null` unknown. Cause unknown, not typed.
  - `useStoryTopicQuery` in the strict run on #156: `AiTrendCore.hook` `null` again (as 12-04); two GETs right after had
    strings. Cause unknown, not typed. The strict harness does not cache a failing answer.
- Merged as delegated: TwitterInternalAPIDocument #1167 (Update Document, head b04f6c86; master 633c4d5, `develop` stays),
  `tiad_check.py` against 1a71660: no anomaly. Web client: operations 917 -> 918 (+ `GrokBotInXChatSettings`), queryIds of
  28 timelines changed (lists, communities, home, bookmarks), switches + `grok_bot_show_all_bots_synced_enabled`,
  `responsive_web_grok_replaces_view_count_enabled` (false), `live_broadcast_captions_notice_*`,
  `complat_x_app_holder_opening_arm`; `responsive_web_cohost_invite_page_enabled` false -> true; - `rweb_xchat_markdown_tables_enabled`
  and the verified-organizations application switches; strings + "(Captions are auto-generated)", - "Trade with". X Pro
  also + `CohostInviteRespondMutation` and the co-host ("bring you on air") strings.
- Dependabot: TwitterInternalAPIDocument #1169 (pygithub 2.11.0, 9a6a708) and #1168 (setup-uv 10.4.2, d69cf4c) merged after
  the local check (`uv sync --frozen`, GraphQL.md reproduced, ruff 82 = master). twitter-tid-deobf-fork #19 (`@babel/cli`
  8 for glob 15, alert #24) fails `npm ci` (ERESOLVE, peer `@babel/core ^8`); replaced by own #20, which removes the unused
  `@babel/cli` (tree: 33 packages removed, nothing else changed; `run:fork` / `run:additional` ok, `run:base` fails as on
  `main`; outputs are randomly named, not comparable). #20 waits for the LGTM (a removal, not a bump); #19 left open.
- New alerts: twitter_api_safe_relay #123 (minimatch GHSA-c859-jr93-m5j4, fixed 11.0.8; 11.0.4 under glob 14.0.3 under
  rimraf, range `^11.0.2` reaches 11.0.12): lockfile-only, not opened for the same reason as #122 (the relay's `test` logs
  in). twitter-openapi-docs #192 (cross-spawn < 6.0.8), left like that repo. Parents: puppeteer 26.1.0, satori 0.64.3,
  webdav 5.12.0, rimraf 6.1.4, `@hono/vite-dev-server` 0.26.1, nothing new.
- No new issue or outside PR in the family. Waiting for review: twitter-openapi #156, twitter-tid-deobf-fork #20. Still
  due, outside this run's budget: the strict run on `placeholder/actions-2026-12-04` (42fc119) and its PR.

## State (2026-12-10)

- Daily run of 2026-12-10, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` c21e79b). The account was not used.
- At 05:00 UTC GitHub had not started the nightly of 12-10 nor TIAD's Generator of 12-10; gone by the nightly of 12-09
  (48251991717, started 07:26 UTC, passed). latest-user-agent, deobf-fork and pair-dict show no newer failure.
- Merged as delegated: TwitterInternalAPIDocument #1166 (Update Document, head 1a71660; master 9c7d710, `develop` stays);
  `tiad_check.py` against 37d38f2: no anomaly. Operations, default switches and strings unchanged in both the web client
  and X Pro; only the account's value of `xchat_automatically_resolve_posts` went false -> true in both.
- New alert twitter_api_safe_relay #122 (cross-spawn GHSA-m6qr-m48x-3xhh, high, `>= 7.0.4 < 7.1.0`, fixed 7.1.0;
  7.0.6 in `pnpm-lock.yaml` under `@modelcontextprotocol/sdk` 1.32.1, whose range `^7.0.5` reaches 7.1.2). The fix is a
  lockfile-only bump inside the parent's range, but no PR was opened: the relay's `test` logs in three times on the PR and
  again on the merge, which this run does not spend (same as alerts #119 to #121 on 12-02). Asked of the maintainer
  together with that earlier question. Nothing was tried locally.
- Parents of the other open alerts: puppeteer 26.1.0 is out (26.0.0 before); the extract-browser alerts still need the
  major step from `^24.7.2` that was asked about, so nothing changes. satori 0.64.3, webdav 5.12.0, rimraf 6.1.4,
  `@hono/vite-dev-server` 0.26.1 have no new release.
- No open Dependabot PR, no new issue or outside PR in the family. Nothing open for review. Still due, outside this run's
  budget: the strict run on twitter-openapi `placeholder/actions-2026-12-04` (42fc119) and its PR, then one wrapper
  release for its spec hash.

## State (2026-12-09)

- Daily run of 2026-12-09, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` e25ed4a). The account was not used.
- At 05:00 UTC GitHub had not started the nightly of 12-09; gone by the nightly of 12-08 (48015395649, started 07:59 UTC,
  passed). TIAD's Generator, latest-user-agent, deobf-fork and pair-dict of 12-08 passed.
- Merged as delegated: TwitterInternalAPIDocument #1165 (Update Document, head 37d38f2; master a3b3660, `develop` stays);
  `tiad_check.py` against the merge base 7955029: no anomaly. Web client: operations 915 -> 917 (+ `LinkSharingScreenQuery`,
  `LinkSharingScreenMutation`), switches 1521 -> 1525 (+ `responsive_web_share_link_attribution_setting_enabled` true,
  `xchat_automatically_resolve_posts`, `premium_business_offers_promo_variant`,
  `responsive_web_max_transparency_short_label_enabled`; `responsive_web_timezone_header_enabled` and
  `responsive_web_twitter_article_free_creation_enabled` false -> true), strings 9023 -> 9030 ("Link sharing" / "Add a sharing
  code to links", a Premium Business discount offer, "Labeled: Adult content"). X Pro: only the account's switch values.
- New alert twitter-openapi-docs #191 (glob <= 14.0.5, transitive in `pnpm-lock.yaml`), left like the rest of that repo.
  No open Dependabot PR. Parents of the other open alerts have no new release (satori 0.64.3, webdav 5.12.0, puppeteer
  26.0.0, rimraf 6.1.4, `@hono/vite-dev-server` 0.26.1).
- No new issue or outside PR in the family. Nothing open for review. Still due, outside this run's budget: the strict run
  on twitter-openapi `placeholder/actions-2026-12-04` (42fc119) and its PR, then one wrapper release for its spec hash.

## State (2026-12-08)

- Daily run of 2026-12-08, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` 8d11c9b). The account was not used.
- At 05:00 UTC GitHub had not started the nightly of 12-08 nor TIAD's Generator of 12-08; gone by the nightly of 12-07
  (47745957727, passed). latest-user-agent, deobf-fork and pair-dict show no newer failure.
- No open PR in any repository of the family (no Update Document, no Dependabot), no new alert, no new issue or outside PR.
  Parents of the open alerts have no new release (satori 0.64.3, webdav 5.12.0, puppeteer 26.0.0, rimraf 6.1.4,
  `@hono/vite-dev-server` 0.26.1). Nothing open for review. Still due, outside this run's budget: the strict run on
  twitter-openapi `placeholder/actions-2026-12-04` (42fc119) and its PR, then one wrapper release for its spec hash.

## State (2026-12-07)

- Daily run of 2026-12-07, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` 73cb1cd). The account was not used.
- The nightly of 12-07 (47745957727, started 03:58 UTC) passed. TIAD's Generator, latest-user-agent's update, deobf-fork's
  Daily and pair-dict ran on schedule and passed.
- Merged as delegated: TwitterInternalAPIDocument #1164 (Update Document, head 7955029; master c068b18, `develop` stays);
  `tiad_check.py` against the merge base d5e8fbe: no anomaly, the range only changes `serverDate` /
  `xchatEmbedBuildFetchedAt` in the two `MetaData.json` (operations 915 / 930, switches 1521 / 1520, strings 9023 / 9014, all
  unchanged). Nothing new of X.
- No open Dependabot PR, no new alert (the newest are twitter-openapi-docs #189 / #190 of 12-05). Parents of the open alerts
  have no new release (satori 0.64.3, webdav 5.12.0, puppeteer 26.0.0, rimraf 6.1.4, `@hono/vite-dev-server` 0.26.1).
- No new issue or outside PR in the family. Nothing open for review. Still due, outside this run's budget: the strict run
  on twitter-openapi `placeholder/actions-2026-12-04` (42fc119) and its PR, then one wrapper release for its spec hash.

## State (2026-12-06)

- Daily run of 2026-12-06, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, already at
  `main` c976b2e). The account was used for the local checks only: three single TS e2e tests and one twitter-snap-api render.
- The nightly of 12-06 (47604421689, on 952cbb2, started 03:40 UTC) failed before any X request: `wget` of
  openapi-generator-cli 7.26.0 from Maven Central exited 8 (server error response). The same URL answered 200 from here at
  05:00 UTC; rerun with `--failed`, attempt 2 passed. TIAD's Generator, latest-user-agent's update, deobf-fork's Daily and
  pair-dict ran on schedule and passed.
- Merged as delegated: TwitterInternalAPIDocument #1163 (Update Document, head d5e8fbe; master ff2214b, `develop` stays);
  `tiad_check.py` against the merge base: no anomaly, the range only changes `serverDate` / `xchatEmbedBuildFetchedAt` in
  the two `MetaData.json` (operations 915 / 930, switches 1521 / 1520, strings 9023 / 9014, all unchanged). Nothing new of X.
- Dependabot merged: twitter-openapi #155 (setup-uv 10.4.1 in four workflows; `build` green, e4674cf; its `test-python`
  `pull_request_target` runs ended in `startup_failure`, cause not checked), twitter-openapi-typescript #190 (`@types/node`,
  tsc-alias, vitest 5.1.2, lock only; no PR check, checked locally on master and the PR: `npm ci`, `npm run build`, lint
  with the same 2 errors / 5 warnings / 1 info, e2e `getUserByScreenName`, `getHomeTimeline`, `guest.test.ts`; d1e90fb,
  publish run passed), twitter-snap #133 (`@oclif/core` 5.1.15, puppeteer 25.19.0, satori 0.64.3; 48c7a7a) and #134 (hono,
  oclif, vite 8.4.1; its CI ran before #133, so the merge of both was checked locally with `pnpm install --frozen-lockfile`
  and `pnpm build`; ed321ab, publish and Docker passed). `tests` on master (47611158666): attempt 1 failed in four of six
  jobs, attempt 2 in one (`windows-latest, lts/*`), each time only `thread_to_image` / `thread_to_video` (ENOENT on the
  output dir, the SpaceX thread read as guest; the other 56 passed); attempt 3 passed. Both PRs had passed all six jobs.
  Why the thread tests failed is unknown; not looked into beyond the logs.
- New alert twitter-snap-api #132 (minimatch GHSA-3924-r96c-gp9w, 11.0.6 to 11.0.9, fixed 11.0.10; 11.0.8 under twitter-snap
  0.4.3 → `@oclif/core` 5.1.12 `^11.0.1`): own #33, lockfile only (minimatch 11.0.10), frozen install, `tsc --noEmit`,
  build, biome lint and the test `GET image /twitter` with the cookie; merged as a delegated bump (main b1232e6), Docker
  passed, alert fixed.
  Twitter-snap's Dependabot security run after the merges reported `security_update_not_possible` three times; its
  minimatch 9.0.9 (devDependencies) still sits in #239 / #227. New twitter-openapi-docs alerts #189 / #190 (dompurify) are
  left like the rest of that repo. Parents of the other open alerts have no new release (satori 0.64.3, webdav 5.12.0,
  puppeteer 26.0.0, rimraf 6.1.4, `@hono/vite-dev-server` 0.26.1).
- No new issue or outside PR in the family. Nothing open for review. Still due, outside this run's budget: the strict run
  on twitter-openapi `placeholder/actions-2026-12-04` (42fc119) and its PR, then one wrapper release for its spec hash.

## State (2026-12-05)

- Daily run of 2026-12-05, by the scheduled task, in the worktree of 12-04 (branch `t3/daily-maintenance-run`, links, jar
  and venv in place, fast-forwarded to `main` 9337151). The account was used for one twitter-snap-api render only.
- The nightly of 12-05 (47476491848, on 952cbb2, started 04:02 UTC) passed, as did the one of 12-04 11:24 UTC after #154.
  The `useStoryTopicQuery` `hook: null` of 12-03 has not come back. TIAD's Generator, latest-user-agent's update,
  deobf-fork's Daily and pair-dict all ran on schedule and passed.
- Merged as delegated: TwitterInternalAPIDocument #1160 (Update Document, head a47d4f9; master e2c54fd, `develop` stays),
  `tiad_check.py` against the merge base 1fba67f: no anomaly. Web build 3d62a65 → 3f62cf0, X Pro 3cf4a50 unchanged.
  Web client: operations 914 → 915 (+ `CohostInviteRespondMutation`), twelve queryIds changed (`BroadcastQuery`,
  `userHoverCardBodyQuery`, `userHoverCardCachedQuery`, `composerCardPreviewQuery`, three `businessInsights*`,
  `tweetMediaQuery`, `composerQuotedTweetQuery`, `createTweetNoteTweetMutation`, `liveEventCardVideoQuery`,
  `composerTweetMediaQuery`); switches + `responsive_web_cohost_invite_page_enabled` (false) and
  + `responsive_web_twitter_article_free_creation_enabled` (default false, the account true; X Pro: the account's value
  false → true); ten strings, nine of them about a host bringing a guest "on air" in a livestream ('Go live with {host}?',
  '@{screenName} is live with @{liveWithScreenName}, click to watch', ...). Four items of this range
  (`complat_wallet_sheet_address_arm` `card` → `card_reprice`, the article media limit 25 → 100, the `epl` id, the
  parent / guardian string) were already in the 12-04 State; `docs/json` of 1fba67f, the head merged with #1159, still
  has `card`, so the 12-04 list did not describe the range it was given. Why is not checked.
- Dependabot, TwitterInternalAPIDocument (no PR checks, local check of REFERENCE "Other repos" on master + the PR:
  `uv sync --frozen`, `gen_md_graphql` reproduces `docs/markdown/GraphQL.md`, `ruff check` clean): #1162 pandas 3.1.2
  (232d231) and #1161 setup-uv 10.4.1 in both workflows (e2b5bf2) merged.
- New alert twitter-snap-api #131 (ws GHSA-37g9, fixed 8.23.0; ws 8.22.0 under twitter-snap 0.4.3 → puppeteer 25.16.0 →
  puppeteer-core `^8.22.0`): own #32, lockfile only (ws 8.23.1), frozen install, typecheck, build, biome lint and the test
  `GET image /twitter` (200) with the cookie; merged as a delegated bump (main 0fafaf2), Docker passed, alert fixed.
  The other open alerts are unchanged; their parents have no new release (satori 0.64.3, webdav 5.12.0 with minimatch
  11.0.3, puppeteer 26.0.0, rimraf 6.1.4, `@hono/vite-dev-server` 0.26.1).
- No new issue or outside PR in the family (three on fa0311/DMMGamePlayerFastLauncher, outside it). Nothing open for review.
  Still due, outside this run's budget: the strict run on twitter-openapi `placeholder/actions-2026-12-04` (42fc119) and
  its PR, then one wrapper release for its spec hash.

## State (2026-12-04)

- Later the same day, with the maintainer: twitter-openapi #154 merged on the LGTM (main 952cbb2, `build-test`
  passed). The maintainer delegated dependency bumps, mine included, unless the bump needs a code change (CLAUDE.md,
  memory). Merged on that: twitter-openapi-typescript #186 (master f7e4300), latest-user-agent #7 (40e04d3),
  twitter-snap #130 and #128 (1efae1e, b525a21; `publish` passed with nothing to publish, Docker passed), private_bot #13
  (3c30366, Docker deploy passed; its Dependabot security run fails again, as on 11-13). latest-user-agent #9
  (`@hono/node-server` `^2.1.11` for alert #21, no source change; `tsc`, `collect` 18 keys with main's header names)
  merged (9bbbc92) after #7's `update` run on `main` passed on all three OSes (080b992). The release chain of #154 is open for review:
  twitter_openapi_python #91 (generated 0.1.10, wrapper 0.1.11: `grok_post_id` becomes `str` in Python) and
  twitter-openapi-typescript #187 (generated 0.1.11, wrapper 0.1.11; the wrapper lock follows once npm has 0.1.11).
  Each was checked with two e2e tests (`ExplorePage`, `HomeLatestTimeline`), the Python one also on the three failing
  dumps. After them: twitter-snap and private_bot on the new clients, then the twitter-snap release question of 11-30.
  The scheduled task's own prompt still says that only Dependabot and Update Document are merged; CLAUDE.md governs.
- Then the maintainer LGTM'd both regenerations: twitter_openapi_python #91 (PyPI generated 0.1.10, wrapper 0.1.11)
  and twitter-openapi-typescript #187 (npm generated 0.1.11, wrapper 0.1.11) merged and published. As delegated
  dependency bumps without a source change: twitter-openapi-typescript #188 (wrapper lock on generated 0.1.11),
  twitter-snap #132 (clients ^0.1.11; 6 `unit-tests` passed, `publish` found 0.4.3 already on npm, Docker passed) and
  private_bot #15 (clients ^0.1.11; `build`, `lint` locally, Docker deploy passed). Open: the twitter-snap release
  question of 11-30 (0.4.3 is still the published version, now behind master by the client bumps).
- Then, on the maintainer's question about the release and the other repositories: twitter-snap master differs from 0.4.3
  (60f2485) only in `package.json` lower bounds and the lockfile, no source; 0.4.3 asks for the clients at `^0.1.8`, so a fresh
  install already gets 0.1.11. twitter-snap-api #29 (lockfile only: clients 0.1.8 → 0.1.11 under twitter-snap 0.4.3; typecheck,
  build, lint, `GET image /twitter` with the cookie) merged; its Docker run failed because BtbN's `latest` dropped n9.0
  (REFERENCE), fixed by #30 (`build.sh` on n9.1; `GET video /twitter` on n9.1, nvenc h264 / hevc on the sandbox GPU) and all four
  images built on 2091010. private_bot Dependabot #14 (fast-xml-parser 5.12.1, ws 8.23.1; frozen install, build, lint, three
  tests) merged, deploy passed, alerts #215 / #216 closed; #211 / #214 (minimatch under webdav) stay. Its Dependabot security run
  and twitter-snap-api's (fflate) fail as before. Account today: also one `TweetResultByRestId` and three renders.
- Then the maintainer approved the three items ("3件やって良い"):
  - Error reasons: twitter-snap-api #31 answers errors with their message (was Hono's `Internal Server Error`); the callers show it:
    private_bot #16, twitter-snap-discord #15, twitter-snap-bookmarklet #8 (also `onError`). All wait for the LGTM; #31 first.
  - Recording session (`tools/record_actions.py`, now with follow / unfollow of @elonmusk and REST header capture; and
    `record_feedback.py`), every side effect reverted: the unfollow step failed on the new creator-profile UI (REFERENCE), the
    account followed @elonmusk until it was unfollowed by hand right after the run (UserByScreenName `following: false` after);
    `sweep_leftovers.py` found no list / draft / tweet; the likes / bookmarks it lists are older, of other accounts. Applied:
    `CreateTweet`, `Favoriters`, `ListOwnerships`, `ListCreationRecommendedUsers`, `ListEditRecommendedUsers` (queryId,
    `post_ctas_fetch_enabled` true and two new features) and `HomeLatestTimeline` `@method` POST → GET (the spec's method; the
    transaction id was hashed with POST). Single GETs of the five GET operations: new == old body, 8/8 clean, `ListOwnerships`
    answers `errors` code 214 on `default_banner_media_results` with the old values too (cause unknown). Branch
    `placeholder/actions-2026-12-04` (42fc119) in twitter-openapi, no PR yet: the strict run of the day was spent, so the PR
    follows the strict run on that branch. Recordings in `recordings/actions_2026-12-04/` and `recordings/feedback_2026-12-04/`.
    Still not recorded (no page reached them): `UserTweets`, `UserTweetsAndReplies`, `UserMedia`, `DelegatedAccountListQuery`,
    `BirdwatchFetchContributorNotesSlice`, `affiliatesQuery`, `CommunityHashtagsTimeline` (the community had no Hashtags tab),
    `DmAllSearchSlice`, `PremiumContentQuery`, `useSubscriptionProductDetailsQuery`, `BroadcastQuery`.
  - REST transaction id: twitter-openapi-typescript #189 and twitter_openapi_python #92 (0.1.12, the three REST POSTs). Wait for the
    LGTM; when the placeholder PR is merged first, its spec hash goes into these PRs so the wrappers are released once.
- LGTM of the six: twitter-snap-api #31 (image built), then private_bot #16, twitter-snap-discord #15, twitter-snap-bookmarklet #8
  (Docker deploys passed), twitter-openapi-typescript #189 and twitter_openapi_python #92 (npm / PyPI wrapper 0.1.12) merged.
  The placeholder PR therefore brings one more wrapper release for its spec hash. twitter-snap / private_bot / twitter-snap-api
  locks stay on wrapper 0.1.11: none of them calls the REST POSTs.

- Daily run of 2026-12-04, by the scheduled task (recreated on 12-03), in a fresh worktree (branch
  `t3/daily-maintenance-run`) without cookie link, jar or venv: set up as in "Daily run"; the workspace's own
  `twitter-openapi/` (main dd3c967, strict client current) served the diagnostic GETs. GitHub's schedules are back in
  the account: TwitterInternalAPIDocument's Generator (12-03 20:46 UTC), latest-user-agent's update (20:48),
  deobf-fork's Daily (21:23), the nightly (21:57) and pair-dict (12-04 00:15) all ran. Why they stayed out on 12-02/03
  is still unknown.
- The nightly of 12-04 (47212235841, on dd3c967) failed in three calls. Diagnosed with single GETs (dumps in the
  workspace's `recordings/nightly_2026-12-04/`, the strict run's cache in `recordings/strict_2026-12-04/`; the
  offline set `validate_args.json` no longer exists, so nothing was run against it):
  - `ExplorePage`: `Not defined: EventSummaryAdMetadataContainer.showOverlayOnFirstCard`, reproduced: the page's one
    promoted trend has `{allowSpineClicks, isQuickPromote, renderSalesCtaWebsiteCard, showOverlayOnFirstCard}`; the
    strict run got the same keys again. No sample with the old two-key shape (typed in 70f31db, 10-16) could be
    fetched: `GenericTimelineById` (trending) and `ExploreSidebar` have no promoted trend. The tweet ads'
    `AdMetadataContainer` already has both keys (51 occurrences in the strict run).
  - `SearchTimeline` page 2 of `elonmusk`: `Media.grok_post_id` `''` against `format: uuid`. Today's pages 1 and 2 of
    that query have no `grok_post_id`; `grok imagine` and `#GrokImagine` (Top) give 20 media with a UUID (the
    control) and 8 with `""`, on 4 intact videos of 12-02/03 among UUID media of the same days.
  - `useStoryTopicQuery`: `AiTrendCore.hook` `null`. Not reproduced: 23 items (`For You` limit 3 and 20; `News`,
    `Sports`, `Entertainment` give no item) all have a string. Cause unknown, not typed.
  The first two are twitter-openapi #154 (two optional booleans; `grok_post_id` as a pattern for a lowercase UUID or
  `""`, which turns the Python type from `UUID` into `str`). Main's client fails on 3 of the 13 dumps, the branch's on
  none; one strict run on the branch: 130 calls at 1.0, every answer 200 (its `useStoryTopicQuery` passed);
  `build` green. Not done: a look at the real web client. Waits for the LGTM; the nightly stays red until then.
- Merged as delegated: TwitterInternalAPIDocument #1159 (Update Document; master 6fbc004, `develop` stays).
  `tiad_check.py` against the merge base 0cca2c4: no anomaly (with `origin/master` as the old side it lists files
  outside `docs/`, master's own commits since the fork point: compare with `git merge-base`). Web build a01d11a →
  3d62a65, X Pro a01d11a → 3cf4a50; operations 914 / 930 unchanged, no queryId changed. Switches:
  `responsive_web_grok_usage_limit_x_subscription_switch_enabled` now in the defaults (false; X Pro too),
  `responsive_web_twitter_article_free_creation_enabled` (X Pro, false), `responsive_web_twitter_article_media_limit`
  25 → 100, `complat_wallet_sheet_address_arm` `card` → `card_reprice`, for the account `manage_store_source_app`
  false → true and `subscriptions_upsells_home_sidebar_grok_bot_offer_black_friday` true → false, the `epl` id of
  `x_sports_hub_home_timeline_ids` changed. One string: 'Your parent or guardian needs to approve this follow
  request.' The public scripts were not read.
- No Dependabot PR was open. No issue or outside PR since 12-03, no release chain step due. twitter-openapi-typescript
  #186, twitter-snap #128 and #130 and private_bot #13 are still `clean` and wait for the LGTM.
- latest-user-agent: three alerts opened at the merge of #6 (12-03 09:41 UTC, advisories of 10-01 to 12-01). Own #7:
  zod 4.5.2 → 4.6.7 (`^4.5.2`) and ws 8.21.3 → 8.23.1 (selenium-webdriver `^8.21.3`), lock only; frozen install,
  `tsc --noEmit`, `pnpm run collect` on main and branch (18 keys, same header names). Left open and asked: #21
  `@hono/node-server` GHSA-rmxm-3fg6-px4f (`serveStatic`; every 1.x from 1.19.10, fix 2.1.3, outside `^1.14.0`;
  `src` uses `serve` only). twitter-openapi-docs got 19 more alerts at its merges of 12-03 (not looked at, as before).
- webdav 5.12.0 (12-03 20:38 UTC) pins minimatch `11.0.3` exactly: it reaches the fix of private_bot #211
  (GHSA-g3hv, fixed 11.0.1) but 11.0.3 is in GHSA-c859, -cf2h and -hqmv, so no PR. satori 0.64.3,
  `@hono/vite-dev-server` 0.26.1 are still the newest; puppeteer 26.0.0.

## State (2026-12-03)

- Later the same evening, with the maintainer: twitter-tid-deobf-fork #15 and latest-user-agent #6 merged on their
  LGTM (b4a2652, 2bdafa1; each push starts the repository's own workflow, no account). pixiv-latest-version is no
  longer maintained and was removed from this workspace. The obsolete Dependabot PRs extract-browser #2 and
  latest-user-agent #2 were closed (Dependabot PRs are delegated: merge or close). twitter-openapi-docs stays as it
  is. deobf-fork's push run of b4a2652 committed 19a0abd, `run:base failed run:fork succeeded run:additional
  succeeded`, the first `succeeded` since 2025-09-04.
- Session by hand, 18:10 to 19:40 JST. The home volume had lost the JRE, the jar, the venv, Playwright and every
  submodule checkout (bootstrap cloned all 19, its install lines ran through), and `list_scheduled_tasks` was empty:
  "Daily maintenance" was created again as in "Daily run" (next run 12-04 14:00 JST). The maintainer's answers: the
  six new repositories are all maintained; the deobfuscation and the two switched-off workflows are looked at and
  fixed where that is possible, otherwise left. The account was not used.
- Schedules: at 09:30 UTC still no scheduled run in any of the 19 repositories since pair-dict's of 12-02 20:39 UTC
  (pair-dict's slots of 00:00, 04:00 and 08:00 missed), while every workflow is `active`, githubstatus says "All
  Systems Operational" and vercel/next.js has scheduled runs at 08:50, 08:57 and 09:08 UTC. Push and Dependabot
  runs start normally in the account (deobf-fork's `Daily` on the merges below). The maintainer asked whether this
  is GitHub's delay; what was found: missed slots do not arrive later, and the community thread
  https://github.com/orgs/community/discussions/185355 (scheduled runs stop while `workflow_dispatch` works,
  reports from 2026-01 to 11-23) quotes a reply that a push to the default branch resyncs the schedules; others
  there say it did not help them. Cause unknown. For the next run: whether `twitter-tid-deobf-fork` (`Daily`, 22:00
  UTC) and `twitter-openapi-docs`, which got human pushes to `main` at 09:21 and 09:26 UTC, have scheduled runs
  again while the others do not.
- `twitter-tid-deobf-fork`: why `run:fork` / `run:additional` fail since 2025-09-05: X's `ondemand.s` of that day
  starts with a Sentry debug-id `!function(){...}()`, which `getStringDeobfFuncs` took for the string shifter, and
  today's build also has the shifter inside a sequence and temporaries in proxy arguments. Fix: #15 (below). Control:
  with #15 the `source/a.js` of 161f6c6 (2025-09-04) gives `fork.js` and `additional2.js` identical to that commit's,
  apart from the random object names. `run:base` (obfio's `deobf.js`) fails since before 2025-09-02 and is not
  touched. Merged as delegated: Dependabot #6, #8, #9, #10, #16, #17, #18 (lock; #18 also `@babel/core` `^7.29.17`),
  each batch checked with the control: outputs identical to 161f6c6's. No alert left.
- `x-client-transaction-id-extract-browser`: local e2e = puppeteer with `/usr/bin/google-chrome`, a page whose user
  agent has `HeadlessChrome/` replaced by `Chrome/` (as pair-dict does; without it `crypto.subtle` is missing),
  `createSession` on x.com as guest, `initKeyConverter` returns a key with `obfiowerehiring`. Merged #3, #4, #6, #7
  (main and each branch gave the key). Own #5 closed unmerged: #6 + #7 were the same change minus ip-address, whose
  alerts #3 had already fixed. #2 (tar-fs 3.0.9, 2025-06) is a conflict and obsolete (the lock has 3.1.1); left open.
  `pnpm install --frozen-lockfile` exits 1 here on pnpm 12's ignored puppeteer build script, on main as well. Six
  alerts are left: basic-ftp 5.3.1 (fixed in 6.2.x), zod 3.25.76 (4.6.6), extract-zip 2.0.1 (no fix). Puppeteer
  24.43.1, the newest in `^24.7.2`, still pulls all three; they need puppeteer 26 (asked).
- `twitter-openapi-docs`: the site (Pages from `main` `/docs`, the committed build of 2023) loads the spec at run
  time from twitter-openapi's `main`, so it is current without a rebuild; the two `dev` entries of its URL list
  answer 404 (no `dev` branch). `Builder` (switched off for inactivity) only rebuilds and pushes to `master`, a
  branch that does not exist: left off. Merged #3 (semver, lock) and #5 (vite 4.2.0 → 6.4.5, Dependabot's
  replacement of #1): built with pnpm 8 (`npx -y pnpm@8`, the lock is v6), main's and the PR's build served locally
  render the same Swagger UI (93 operation blocks, screenshots byte-identical). `docs/` was not rebuilt. 100 alerts
  are left, mostly axios, dompurify and minimatch under swagger-ui-react 4 (Dependabot: `latest-resolvable-version`
  axios 1.4.0); not looked at further.
- `pixiv-latest-version`: `Daily` (switched off on 2026-04-20 after failures) cannot be fixed as it is: pixiv.net
  is now a Next.js app (`pixiv-web-next`) on every page tried, there is no `common-path` script with
  `version:"..."` any more, and the real web client (Chrome, no login, three pages) sends its nine `/ajax/` requests
  without `version`. Pages carry a 40-hex `buildId`; whether that is a successor is unknown. Left off.
- `latest-user-agent`: own #6 (hono and @hono/node-server inside their ranges, seven alerts). `pnpm run collect` on
  Linux (desktop display) gave 18 keys with the same header names per browser on main and on the branch. Dependabot
  #2 (idna, `requirements.txt` gone) is obsolete; left open.
- Daily run of 2026-12-03, by the scheduled task. GitHub started no nightly for 12-03, and the run went by the one of
  12-02 (12-01 23:07 UTC, passed). Observed at 14:10 JST: no scheduled run has started in any of the 19 repositories
  since pair-dict's of 12-02 20:39 UTC. Missing are the Generator of TwitterInternalAPIDocument and the update of
  latest-user-agent (21:00 UTC), the Daily of twitter-tid-deobf-fork (22:00), the nightly (23:00) and pair-dict's slots
  of 00:00 and 04:00. GitHub's status page lists "Incident with Webhooks and Actions" for 12-02 16:26 to 20:51 UTC
  ("Some Actions workflow runs may be delayed or fail to start") and said "All Systems Operational" at 14:00 JST. The
  control: home-assistant/core and vercel/next.js have scheduled runs in every hour from 12-02 21:00 to 12-03 05:00
  UTC. And pair-dict's workflow, started by hand at 05:07 UTC (no account in it), ran and passed (30 pairs, main
  fe49729). So GitHub's schedule works elsewhere and Actions runs for the account; why the account's schedules stay
  out is unknown. pair-dict's had been thin before the incident: two runs on 12-01 and one on 12-02, where 11-28 to
  11-30 had six a day. The nightly and the Generator spend the account and were not started. No "Update Document" PR
  exists (`develop` 0cca2c4 is what #1158 merged), so the documents show nothing new of X. Asked of the maintainer:
  whether the nightly (`gh workflow run live-test.yaml -R fa0311/twitter-openapi`) and the Generator are started by
  hand, and whether a daily run may start them itself on a day without a scheduled run. For the next run: which
  repositories have scheduled runs again, and whether pair-dict, whose main moved through the run started by hand,
  differs from the others in that.
- The same run, the thirteen repositories: no Dependabot PR is open, no alert is new (looked at again at the end; the
  newest is twitter-snap's of 12-02 05:26 UTC), no issue or outside PR since 12-02, no failed workflow run, no release
  chain step due. Every default branch is where the run of 12-02 left it (pair-dict's moves by itself).
  `@hono/vite-dev-server` 0.26.1, webdav 5.11.0 and satori 0.64.3 are still the newest; puppeteer-core 26.0.0 came out
  on 12-02 08:25 UTC (twitter-snap locks 25.18.1; a major that Saturday's weekly group may bring).
  twitter-openapi-typescript #186, twitter-snap #128 and #130 and private_bot #13 are still mergeable (`clean`) and
  wait for the LGTM. The account was not used.
- satori 0.64.3 gives what 0.64.2 gives. On twitter-snap master a6eec0c `pnpm add satori@^0.64.2` now resolves 0.64.3
  and leaves `pnpm-workspace.yaml` alone. Rendered as guest with 0.64.3 and with 0.64.2 from two scratch copies, seven
  posts in two themes (the five of `tools/og_compare`, SpaceX 2112637394654822514 and 1786759044948189202): the
  `<svg>` heights of all 18 satori calls are equal, 14 of them with a fraction (530.75 … 678.015625); the ten PNGs
  are byte-identical; the decoded video streams of the four mp4s are identical (`ffmpeg -map 0:v -f md5`; the files
  differ, equal in size). The first frame of both video posts on 0.64.3 has pinkish pixels in two adjacent rows under
  the video (`e2badf`, `f1d0f0`); the 0.63.2 frame of 12-02 has none. Nothing is pushed, and the question of the point
  on satori below stands as asked.
- The maintainer added six submodules to this repository on 12-02 (four commits, 16:06 to 16:48 JST, pushed from
  elsewhere; no document changed with them). `CLAUDE.md` names the repositories of the family without them, and what
  the sandbox is to do there was not said. This run read them and merged, pushed and started nothing there. Observed:
  - `latest-user-agent` (main d2ee067): browser headers as JSON, written daily by its `update` workflow (cron 21:00
    UTC, last run 12-01). `header.json` is fetched from raw.githubusercontent.com by twitter-openapi's harness (the
    nightly), TwitterInternalAPIDocument's `lib/twitter.py`, twitter-snap's pixiv service and `tools/graphql_get.py`.
    7 alerts (6 medium, 1 low). Dependabot #2 (idna, 2024-04) changes a `requirements.txt` the repository no longer
    has, a conflict.
  - `pixiv-latest-version` (main 549b8e3): pixiv's build id in `version.txt`. Its `Daily` workflow is
    `disabled_inactivity`; last run 2026-04-20, last commit 2026-02-18. No alert, nothing open, and nothing in the
    workspace reads it (grep).
  - `twitter-openapi-docs` (main 1c68024, last commit 2023-09-19): a vite site with twitter-openapi as a submodule.
    Its `Builder` workflow is `disabled_inactivity`. 136 alerts (2 critical, 54 high). Dependabot #3 (semver,
    2023-08, lock only, clean) and #1 (vite, 2023-06, a conflict).
  - `twitter-tid-deobf-fork` (main bcc1519, 80 stars): a daily deobfuscation of X's transaction id script (cron
    22:00 UTC, last run 12-01). The workflow runs end as successes while every commit since 2025-09-05 says
    `run:base failed run:fork failed run:additional failed`; the last one with a `succeeded` is of 2025-09-04. Why
    they fail was not looked at. 15 alerts (10 high). Dependabot #6, #8, #9, #10 (2025-04 to 2026-04, lock only,
    clean). Issues #4 and #5 from others (2025-04).
  - `x-client-transaction-id-extract-browser` (main 8455a23, last commit 2025-11-09, npm 0.0.3): puppeteer and the
    generater; no workflow. 22 alerts (1 critical, 12 high; on basic-ftp, ip-address, js-yaml, extract-zip, ws and
    zod). Dependabot #3 (ip-address, 2026-10) and #4 (basic-ftp, 2026-11) are lock only and clean, #2
    (tar-fs, 2025-06) is a conflict. Own issue #1 "docs". pair-dict depends on it (`^0.0.3`).
  - `x-client-transaction-id-generater` (main 3cdb520, last commit 2025-04-29, npm 0.0.7): no workflow, no alert,
    nothing open. extract-browser (`^0.0.6`) and the TS wrapper (`^0.0.7`) depend on it.
  None has a `dependabot.yml`: the ten PRs are security updates. Not merged, although Dependabot merges are delegated
  in every repository: three of the six are written by their own workflows, one has not moved since 2023 (memory:
  generated and automated repositories and dead ends are left alone unless asked), the PRs are up to three years
  old, none of the six has a check on a PR, and in the four with a workflow a push to `main` starts it. Asked of
  the maintainer: which of the six the sandbox maintains
  (Dependabot merges, alerts, the daily survey), and whether the failing deobfuscation and the two workflows GitHub
  switched off are to be looked at or left.

- Daily run of 2026-12-02, by the scheduled task. The nightly of 12-02 (12-01 23:07 UTC, on dd3c967) passed with 130
  calls. Merged as delegated, each with a merge commit: twitter-snap #129 (Dependabot's security group: glob 14.0.4 →
  14.0.7 under `rimraf`, lock only; `tests` green in all six jobs; 14.0.7 came from the package's GitHub Actions through
  trusted publishing, with a provenance attestation; master 5639db7, where `tests`, `publish` (nothing published,
  0.4.3) and the Docker build passed), twitter-snap #131 (the same group half an hour later: cross-spawn 7.0.6 →
  7.1.2 under `oclif`, dev, lock only; `tests` green in all six jobs; master a6eec0c, where `tests`, `publish`
  (nothing published) and the Docker build passed) and
  TwitterInternalAPIDocument #1158 (Update Document; master 5a58063, `develop` stays): `tiad_check.py` reported no
  anomaly on its 126 files. No issue or outside PR since 12-01, no release chain
  step due, no failed workflow run other than Dependabot's five update runs (the point on the new alerts).
  twitter-openapi-typescript #186, twitter-snap #128 and private_bot #13 are still mergeable and wait for the LGTM;
  #128 and the new #130 merge with master a6eec0c and with each other without a conflict (trial merges).
  x-client-transaction-id-pair-dict: GitHub started
  one scheduled run since the rerun of 12-01 (12-01 22:19 UTC, passed). The account was not used.
- What #1158 shows of X: both clients' documents move from build deb8735 to a01d11a. No operation is added or
  removed (914 / 930); five queryIds change (`createTweetNoteTweetMutation`, `viewerQuery`, three BusinessInsights
  queries), none of them a placeholder operation, and the placeholder differs from the documents in the same 16
  queryIds as before. Switches: `manage_store_source_app` (false; none of the 900 listed scripts names it),
  `xchat_grok_bots_claim_gating_enabled` (true), for the account
  `responsive_web_grok_usage_limit_x_subscription_switch_enabled` (false) and `payments_auth_token_with_jwt_enabled`
  false → true. Four strings: 'Message limit reached', 'Image limit
  reached', 'Reset usage by switching to the X Subscription.', 'Switch to X Subscription'. Read in the public scripts
  of a01d11a (the old build's were not fetched, so what of this code is new is not known): the Grok upsell banner
  (`shared~bundle.Grok~bundle.GrokDrawer~loader.Markdown`) shows a second variant, `x_subscription_switch_banner`,
  with these four strings when the usage limit switch is true and a migration offer resolved for the user; its
  button leads to `/i/premium_sign_up?referring_page=grok_limit`, in the Android app's web view to
  `/settings/subscription?entrypoint=migration:grok_limit&migration=1` (there for any Premium subscriber with
  `complat_x_migration_enabled`). With the claim gating switch, the Grok bots of XChat need the user claim
  `xchat_grok_bots` next to the switch of that name; the profile's Message button then opens
  `/i/chat/bots/default?existing=1` for the user id 2085838061347217408. With the JWT switch and a payments origin,
  X Money's session comes from `createSession` / `refreshSession` of a remote module (`session`; its contract check
  throws 'Money core session contract mismatch') that is loaded with that origin as the argument, instead of the
  GraphQL mutation `create_x_payments_auth_token`.
- New alerts since 12-01, all three advisories in twitter-snap and in the relay: glob GHSA-qxr8-q827-836c (fixed in
  14.0.6), minimatch GHSA-cf2h-pxjq-68xw (11.0.0 to 11.0.6, fixed in 11.0.7) and GHSA-hqmv-qgp3-jx75 (11.0.3 to
  11.0.7, fixed in 11.0.8). twitter-snap: #129 has the glob fix (GitHub closed its alert #235 as fixed at 05:26
  UTC); for minimatch, Dependabot's run looked at the three locked versions together (11.0.5,
  5.1.9, 9.0.9), logged `The latest possible version of minimatch that can be installed is 5.1.9` and gave up, so the
  fix is twitter-snap #130 (first commit 6d6f5cf on 5639db7): the lock moves minimatch 11.0.5 → 11.0.10 under
  `@oclif/core` (`^11.0.1`, runtime) and `glob` (`^11.0.5`), five lines, `pnpm-workspace.yaml` untouched. Checked on
  it: frozen install, build, typecheck, lint as on master (23 warnings, 1 info), `--help`, nine posts as guest in two
  themes (14 PNGs byte-identical to master's, the 4 MP4s equal in size, dimensions, frames and duration), `tests`
  green in all six jobs. Not checked: which code calls minimatch. Twenty-five minutes after the merge of #129 GitHub
  opened three more alerts in twitter-snap (05:26 UTC; the advisories are of 12-01): cross-spawn GHSA-ghv9-86vm-4v8m
  (critical, 7.0.0 to before 7.1.0; 7.0.6 under `oclif`, dev), which Dependabot answered with #131 within a
  minute; minimatch GHSA-c859-jr93-m5j4 (7.4.0 to 11.0.7, fixed in 11.0.8), which #130 fixes for 11.0.5 and which
  stays open for 9.0.9; ws GHSA-37g9-w4hg-h9qr (high, 8.x before 8.23.0; 8.22.2 under `puppeteer-core`, `^8.22.1`),
  which was in the list of neither Dependabot run and is the second commit of #130 (05c290f: ws 8.23.1, four lines;
  frozen install, build, typecheck; `src` uses puppeteer for the browser login only, and with the commit puppeteer
  launched its Chrome 157 headless on `about:blank`, evaluated and closed, and `tests` passed in all six jobs; the
  renders were not repeated and the login itself was not run). The same versions are locked elsewhere and had no
  alert yet at 05:30 UTC: ws 8.22.0 in
  twitter-snap-api, twitter-snap-discord, private_bot (the last two also 8.18.2) and
  x-client-transaction-id-pair-dict, cross-spawn 7.0.6 in the relay, minimatch 9.0.9 in twitter-snap-discord,
  twitter-snap-bookmarklet and private_bot; nothing was done there. The relay (alerts #119 to
  #121): glob 14.0.3 and minimatch 11.0.4 sit under `rimraf` only, a dev dependency of six packages; both Dependabot
  runs ended with `No update possible for glob 14.0.3` / `minimatch 11.0.4`, and why they find none is unknown:
  tried locally on main 438bcc0, `pnpm update glob minimatch -r --depth 99 --no-save` (pnpm 11.5.0) moves glob to
  14.0.7, minimatch to 11.0.10, brace-expansion 5.0.12 → 5.1.2 and `@isaacs/nonrecursive-glob-match` 1.0.3 → 1.1.0
  in the lock and nothing else (reverted, nothing pushed, nothing built or tested with it). No relay PR: its `test`
  runs the Playwright suites with the X session in three jobs on every PR and again on the merge, and this run
  starts no suite. Asked of the maintainer: whether the relay gets that PR for three dev-only alerts, alone or
  together with other relay work (the catalog refresh below).
- satori 0.64.2 was tried and is not a PR: with it twitter-snap's output changes, and one change is a defect.
  0.64.3 came out on 12-01 12:22 UTC and pnpm still held it back at this run; `pnpm add satori@^0.64.2` on master
  5639db7 resolved 0.64.2 and left `pnpm-workspace.yaml` alone. The lock then still has fflate 0.7.3 under
  `@shuding/opentype.js` (`^0.7.3`); `pnpm update fflate --depth 99 --no-save` moves that to 0.7.5 and 0.7.3 leaves
  the lock. Rendered as guest with master and with the bump, nine posts in two themes (`tools/og_compare` plus the
  four of 12-01); the control is the minimatch branch, whose 14 PNGs are byte-identical to master's. Observed:
  - All 14 PNGs differ: the ten of unchanged size in 0.8 % to 11 % of the pixels, and the poll's and the SpaceX
    quote's are 24 px lower. A text line is narrower, so more fits. Measured on the first line of SpaceX
    1786759332794880339 (17 px Segoe UI Semilight):
    ink 534 px wide on 0.63.2, 512 px on 0.64.2; headless Chrome gives that string in the same font file 515.3 px
    of advance (514.4 of ink), and the sum of the single glyphs with twitter-snap's 0.25em spaces is 513.9. The
    poll's first line: 543 px on 0.64.2 with "poll." on it, Chrome 548.2 of ink, glyph sum 545.5.
  - The mp4s have a pink row under the video (both themes). The intermediate PNG has the frame's bottom border
    blended with the marker color over two rows (`ecacec`, `f9c9f8` where 0.63.2 has `e6e6e6`, `ffffff`), although
    the marker's path has the same whole coordinates in both SVGs. The SVG is 530.75 high on 0.64.2 and 531 on
    0.63.2; resvg-js makes 531 rows of both and stretches the drawing (shown with a three-rect SVG: height 530.75
    gives `ecacec` on the border row, 531 does not).
  - Where the fraction comes from: 0.64.2's types say the layout is computed at 1/64 px and box edges are drawn on
    whole pixels (`pointScaleFactor`, default 1); the SVG's own height is not rounded. Two sources were found. The
    date row (`bottonWidget`): `line-height: 20px` on the `<p>`, `font-size: 15px` on its spans; both satori versions
    hand a px line height down as a ratio of the parent's font size (16 px here: 15 × 1.25), 0.63.2 rounds the row
    to 19, 0.64.2 keeps 18.75; Chrome gives 20 for the same markup. And a card image with `width: 100%` and no
    height (three such `<img>` in `ogp`): the quote's SVG is 675.265625 high.
  - With the line height moved onto the spans (row 20 px, one more than master) every sampled SVG has a whole
    height except the two of the quote, and the four mp4 frames have no marker pixel.
  Not done, not verified: the card images, the Make it a Quote theme and pixiv, the test suite on 0.64.2, whether
  upstream means the height to stay unrounded (0.64.3 changes nothing in the sampled output, the point of 12-03). Seen on the way: in the
  enlarged corner of master's mp4 the pixels along the arc are pinkish too (no row). Two sheets (`satori-0.64-poll.png`,
  `satori-0.64-video-edge.png`) and the renders behind them (`-before` is master) are in the workspace's
  `screenshot/2026-12-02/`; nothing is pushed. The fflate alerts (twitter-snap #220,
  twitter-snap-api #103) stay open. Asked of the maintainer: take 0.64 with the new text widths and the changes it
  needs in twitter-snap (the date row, an explicit height for the card images; rounding the SVG's height in
  `renderPng` instead is a workaround in my reading), or wait for upstream.
- Daily run of 2026-12-01, by the scheduled task. The nightly of 12-01 (11-30 23:06 UTC, on dd3c967) passed with 130
  calls. No Dependabot PR was open. TwitterInternalAPIDocument #1157 (Update Document) is merged as delegated (master
  e4da4b6, `develop` stays): `tiad_check.py` reported no anomaly. Its 39 files are X Pro's documents moving from build
  51b6321 to deb8735, the build the web documents have had since #1151: `useLoadXMoneyApiLinkPreviewTransferLinkDetailsQuery`
  (929 → 930 operations), 22 queryIds, the five switches and two defaults listed in the point on #1151 below,
  translations in 27 languages and no new string. At the PR's head X Pro's documents equal the web client's in the
  queryId of every shared operation (the 16 others are its column and deck operations), in every switch default and
  in the `en` and `ja` strings. In the web documents only the account moved: `timeline_scroll_pointer_events_optimization`
  true → false, and the experiments `timeline_pointer_events_19084` (treatment) and `grok_xweb_paid_quota_upsell_19862`
  (control) are gone from its impressions. No alert is new; `@hono/vite-dev-server` 0.26.1 and webdav 5.11.0 are still
  the newest, satori is not (next point but one). No issue or outside PR since 11-30, no release chain step due.
  twitter-openapi-typescript #186, twitter-snap #128 (`tests` green in six jobs) and private_bot #13 are still
  mergeable and wait for the LGTM. The account was not used.
- x-client-transaction-id-pair-dict: the scheduled run of 12-01 00:34 UTC (46546371282) failed, the only failed
  workflow run since 11-30. Observed: all 30 navigations ended in `net::ERR_TIMED_OUT at https://x.com/home` within
  130 seconds, `pair.json` was empty and nothing was committed; `main.ts` takes one proxy of the list at random for
  the whole run and opens x.com logged out (it reads no cookie); at 14:05 JST each of the six proxies answered
  `https://x.com/` with 200 twice from the sandbox (curl, 0.5 to 1.2 s); the rerun of the failed job at 14:09 JST
  passed with 30 pairs (main e4086c5). Not established: which proxy the failed run had (the log masks it) and why it
  timed out. GitHub had started no run for the 04:00 UTC slot by 05:10 UTC.
- satori 0.64 came out on 11-30 (0.64.0 at 11:27 UTC, "Match Chrome on more sections of real websites"; 0.64.1 at
  12:00 UTC, "upgrade fflate to 0.7.5"; 0.64.2 at 16:41 UTC; npm lists a provenance attestation for 0.64.2). 0.64.1
  is the first release of the parent that reaches the fix of the fflate alerts (0.64.0 still pins 0.7.3; twitter-snap
  #220; twitter-snap-api #103 gets it through a twitter-snap release). Tried at 14:08 JST in twitter-snap on master b799b63: `pnpm add satori@^0.64.2`
  resolves fflate 0.7.5 and drops `css-box-shadow`, and pnpm 12.11.2 wrote `satori@0.64.2` into
  `minimumReleaseAgeExclude` of `pnpm-workspace.yaml` by itself, the release being 12 hours old. Reverted, and the
  new satori was not run: an unattended run does not exempt a release from that gate. Planned for the next run, once
  `pnpm add` leaves `pnpm-workspace.yaml` alone: the bump as an own PR on master (`package.json`, lockfile) with the
  visual pass of REFERENCE ("twitter-snap"); done on 12-02 as far as the visual pass, which found the changes of the
  point on satori above. When Dependabot's weekly group (Saturday) brings 0.64, that PR is not merged on green
  `tests`: it gets the same findings. Rendered on 0.63.2 as the baseline, as guest, without a failure in 100 s (the
  files were scratch): the five posts of `tools/og_compare/urls.txt` and four of the README and REFERENCE (SpaceX
  1786759044948189202 and 2112637394654822514, teslajapan 2113567187046993971, 1770222178279252062), two themes
  each. For the maintainer: with the bump in, twitter-snap-api's alert closes only after a twitter-snap release, one
  more reason for the release that is open in the next point.
- 2026-11-30, after the daily run, in the same thread with the maintainer: "#89 / #183 の LGTM". twitter_openapi_python
  #89 (master 218e58e) and twitter-openapi-typescript #183 (master c8c762e) are merged with merge commits, the head
  branches deleted. Both `publish` runs passed. PyPI has generated 0.1.9 / wrapper 0.1.10 (installed from PyPI into a
  scratch venv, no call to X: `client.py` pins dd3c967, `CashtagAttachment` has the chart keys and the prompt content
  `header_image`); npm has generated 0.1.10 (5,484 files) / wrapper 0.1.10 (in the packument seven minutes after the
  run). The next PRs of the chain are open and wait for the LGTM:
  - twitter-openapi-typescript #186 (a9d6a27): the wrapper's lockfile on generated 0.1.10, six lines. Checked: `npm ci`
    from the registry, build, lint at 2 errors / 5 warnings / 1 info as on master (with the local `cookies.json` link
    in the directory biome reports a third, `cookies.json format`), the single e2e test `getHomeLatestTimeline` against
    X. Not checked: the rest of the suite. Merging publishes nothing.
  - twitter-snap #128 (5c1f6ae): `package.json` and lockfile on both clients 0.1.10, no version bump. Checked: frozen
    install, build, lint, typecheck; the five posts of `tools/og_compare` as guest in two themes with master and with
    the branch (eight PNGs byte-identical, the two MP4s equal in size, dimensions, frames and duration); one
    cookie-session render with `--limit 1` (the `TweetDetail` path), byte-identical to the guest render of that post;
    `src` reads none of the fields the new models add; `tests` passed in all six jobs. Not checked: the other
    operations of a cookie session.
  - private_bot #13 (411250b): the same bump. Checked: frozen install, build, lint, the three unit tests. The bot
    calls only `TweetDetail` and was not run.
  Open for the maintainer: whether twitter-snap gets a release once #128 is in (the requests it sends move to the
  query versions recorded on 11-20, the sampled renders do not change); twitter-snap-api has nothing to bump until
  then.
- Daily run of 2026-11-30, by the scheduled task. The nightly of 11-30 (11-29 23:05 UTC, the first on dd3c967) passed
  with 130 calls. No Dependabot PR was open. TwitterInternalAPIDocument #1156 (Update Document, the first after #1155) is
  merged as delegated (master 95209d1, `develop` stays): the scheduled Generator of 11-29 21:02 UTC ran on 6e801f2 and
  moved only the dates of the two `MetaData.json` (the builds are deb8735 and, for X Pro, 51b6321, as on 11-29);
  `tiad_check.py` reported no anomaly and no change of an operation (914 / 929), a queryId, a switch or a string. No
  alert is new; satori 0.63.2, `@hono/vite-dev-server` 0.26.1 and webdav 5.11.0 are still the newest. No issue or
  outside PR since 11-29, no failed workflow run, no release chain step due. twitter_openapi_python #89 (659d851) and
  twitter-openapi-typescript #183 (3a9427a) are still mergeable and wait for the LGTM (merged the same day, the
  point above). The account was not used.
- 2026-11-29, after the daily run, in the same thread with the maintainer: "openapiは3件 LGTM". twitter-openapi #150,
  #151 and #153 are merged in that order with merge commits (e7f950d, ab7e01d, dd3c967; #153 as proposed, one object
  with optional keys). Before: a local merge of the three rebuilt `dist/` without a difference. After: `build-test`
  passed on the three merge commits, main's tree equals that trial merge, the strict client of main validates the
  offline set (1144 answers at 1.0) and the 12 cashtag searches that waited for #151, which are in the set now (1156).
  The head branches are deleted. The first nightly on dd3c967 (11-29 23:05 UTC) passed.
- Both client regenerations are moved from 0773fc8 to dd3c967 by two more commits each (`generated: regenerate … from
  twitter-openapi dd3c967`, `wrapper: pin twitter-openapi dd3c967`; versions unchanged) and were merged on 11-30 after the LGTM:
  twitter_openapi_python #89 (659d851) and twitter-openapi-typescript #183 (3a9427a). The added generated diff is
  `CashtagAttachment`, the message prompt models with the two new image models, `TimelineSmartTag` in the union and the
  two enums; no API file. Checked on dd3c967, per wrapper: the single e2e test of `HomeLatestTimeline` against X; all
  1156 answers of the offline set parse, and the package of 0773fc8 is the control (Python: fails on 13, the 12 smart
  tag searches and the header image prompt; TS: drops the chart range and the new prompt fields, passes the smart tag
  through untyped); lint and type check print what they print on master; both packages build (`npm pack --dry-run`
  5,484 files). Not run again on dd3c967: the four single tests of 11-20; never run: the suites. The TS wrapper's
  `npm ci` fails on the branch (`^0.1.10` is not on npm): `package.json` of 7346d40 for the `npm ci`, back, then the
  `--no-save` link of REFERENCE.
- TwitterInternalAPIDocument: the maintainer asked what holds #1151. Established: the generator listed only the chunks
  of the page's name map, and the client's runtime names a chunk file `(names[id] || id) + "." + hashes[id] + "a.js"`.
  Observed on one logged-in GET of x.com/home and one of pro.x.com, made as `lib/twitter.py` makes them (stored in
  `recordings/tiad_chunkmap_2026-11-29/`): web build deb8735 has 658 ids with a name and 982 with a hash, so 324 chunks
  without a name (X Pro 51b6321: 668 / 988 / 320); all 324 answer 200 on the CDN as `<id>.<hash>a.js` (22 MB next to the
  44 MB listed); 46 of the 47 lost operations are defined in one of them with the queryId of master's documents (34
  as `e.exports`, 12 as Relay params), the 47th is the rename `ElectionsTimelineIdFeedQuery`; 108 of the 111 ids that
  listed scripts load and none registers are among the 324, the other three are in neither map; no name is shared by
  two ids (the 109-character cut is not the cause). The fix is #1155 (5e24fb3 on b3e96c8): every id
  of the hash map is listed, the ones without a name under their id (`8e4` in the page is file `80000`), and an
  `e.exports=` without a module id in front is skipped (chunk 47755 bundles the PayPal SDK, on which `marge_exports`
  raised `IndexError`). Checked by running `generator.py` on the two stored pages with the scripts from the CDN: the
  unchanged code reproduces develop's documents for both clients except `MetaData.json`; with the fix the web
  documents have 914 operations (develop 819, master 862), none of develop's lost or altered, the 46 back with entries
  identical to master's, 49 that were in neither (`deleteTweetMutation`, `pinTweetMutation`, `CreateWebSessionBind`,
  …), `API.json` 493258 bytes; X Pro 871 → 929, none lost or altered. Not checked: since when the 49 have been in
  chunks without a name. The maintainer LGTM'd #1155 the same evening: merged (master eb10297), the branch deleted. One
  `workflow_dispatch` run of the Generator on master (46250063714, 14 minutes, as long as the scheduled runs) wrote
  `develop` a86dbfd with the same numbers as the local runs (web 914 operations, `API.json` 493258 bytes, 324 numeric
  keys in `ScriptLoadJson.json`; X Pro 929). `tiad_check.py` then reported no anomaly (862 → 914 and 869 → 929 against
  master, `electionsTimelineIdFeedQuery` the only removal), and #1151 is merged as delegated (master 6e801f2, `develop`
  stays). The next "Update Document" PR, #1156, was merged at the daily run of 11-30.
- Daily run of 2026-11-29, by the scheduled task (`claude-mythos-5-2` again). No run left a commit, a merge or a PR
  between 11-25 and 11-29. The nightlies of 11-27, 11-28 and 11-29 (23:05 UTC the day before; 11-26 passed) failed on
  28049fb on one call each, the first page of `HomeLatestTimeline`: `TimelineMessagePromptContent.headerText` missing.
  The fix is twitter-openapi #153 (next point; merged the same day, see the point on the LGTM of 11-29). Merged as delegated, each with a merge commit: twitter-openapi #152 (pyyaml 6.0.4, ruff 0.17.6; lock
  only; `build` green; main 66c20fd, `build-test` passed), twitter-snap #126 (`@oclif/plugin-plugins` 7.0.18) and #127
  (biome 2.6.9, hono 4.13.22, vitest 5.1.2, two `@types`; `tests` green in all six jobs, #127 again after Dependabot
  rebased it on #126; master b799b63: `tests`, `publish` (nothing published, 0.4.3) and the Docker build passed),
  twitter-openapi-typescript #185 (biome 2.6.9, `@types/node`, vitest 5.1.1; lock only; checked locally against
  master: `npm ci`, `npm run build`, `npm run lint` with the same 2 errors / 5 warnings / 1 info, three single e2e
  tests against X; master 4b8c1af, the publish run passed and npm still has 0.1.9 / 0.1.9), TwitterInternalAPIDocument
  #1154 (ruff 0.17.6) and #1153 (`astral-sh/setup-uv` 10.4.0 in both workflows, the version twitter-openapi's
  workflows run on since 11-21; checked on the merge of both: `uv sync --frozen`, `gen_md_graphql` identical to the
  committed `GraphQL.md`, `ruff check` at 82 findings as on master; master b3e96c8). After the merges #150, #151, #153,
  #89 and #183 are still mergeable. No alert is new; satori 0.63.2, `@hono/vite-dev-server` 0.26.1 and webdav 5.11.0
  are still the newest. No issue or outside PR since 11-25, no failed workflow run other than the three nightlies, no
  release chain step due.
- twitter-openapi #153 (a1f253a on 66c20fd, independent of #150 / #151 and merging with both without a conflict,
  `dist/` included): `TimelineMessagePromptContent.headerText` no longer required, optional `optionalHeaderText`,
  `headerRichText`, `headerImage` (`imageVariants` of `{height, url, width}`); `clientEventInfo` and `onClickCallbacks`
  on the button action; `impressionCallbacks` on `TimelineMessagePrompt`; the callbacks and the event info reuse
  `Callback` and `CtaClientEventInfo` of the half cover. Observed with the placeholder's request: a single GET at 14:01
  JST has, after the top cursor, a `TimelineMessagePrompt` with `contentType: "TimelineHeaderImagePrompt"` (X's Black
  Friday offer for Grok Bot, entry `flip-prompt-message-list-targeted-inline-prompt-black-friday-2026-free-nov27-…`)
  with those keys and no `headerText`; the prompts of `BirdwatchFetchGlobalTimeline` and `UserSuperFollowTweets` of the
  same day (`TimelineInlinePrompt`, `TimelineCompactPrompt`) still have `headerText`, `HomeTimeline` page 1 has no
  prompt; the strict run at 14:10 and single GETs at 14:13 and 14:20 got a first page without the offer. The public
  scripts of builds b0a6ff7 and deb8735 parse the content in one branch per `contentType` (also `TimelineLargePrompt`,
  `TimelineOcfInlinePrompt`), the header image branch reading `optionalHeaderText` as the header text, and
  `loader.MessageHandler` shows `headerImage.imageVariants[0]` and calls `onClickCallbacks` / `impressionCallbacks`.
  Concluded: the request is not off, X did not change the prompts the spec knew, the spec lacked this content type.
  Checked with the branch's client: the recorded answer and the day's five others at 1.0, one strict run (130 calls at
  1.0, every answer 200; its `HomeLatestTimeline` page had no offer, so the new shape rests on the one recorded item),
  the offline set. Not checked: a second item of the type, what decides whether an answer carries the offer, since
  when X has the type, the keys the client reads and the item lacked (`secondaryButtonAction`, `action`,
  `headerImage.backgroundColor`), the page in the real browser. Merged as proposed: one object with optional keys, the
  way the half cover was widened in #141, not a union on `contentType`.
- Seen on the way, no PR: the `HomeTimeline` page 1 stored on 11-25 (`recordings/limited_2026-11-25/`, now listed in
  its `open_args.json`) has one promoted post with `adMetadataContainer.boostCta` (`{actionText: "LearnMore",
  actionUrl, promotedByUserResults: {result: User}}`, next to `isQuickPromote: true`), which the spec does not define:
  `validate_dumps.py` fails on it with `Not defined: AdMetadataContainer.boostCta`, so a nightly fails when such an ad
  is in a page it requests. One object in all stored answers, none in the answers of 11-29. Asked of the maintainer:
  whether to type it from that one item.
- TwitterInternalAPIDocument #1151 was held at the daily run (the cause, the fix and the merge: the point on #1155): `develop` had the web client's build deb8735 (before: a4b9c7a),
  `tiad_check.py` reports the same anomaly (`API.json` 481417 → 430564 bytes) and 47 lost operations, `tiad_chunks.py`
  33 of them on a module that only an unlisted chunk defines and 111 of 662 loaded chunk ids registered by no listed
  script. Since a4b9c7a: the operation `useLoadXMoneyApiLinkPreviewTransferLinkDetailsQuery` (a Relay query
  `get_transfer_link_details(link_id)` in `bundle.Routes`); the switches `payments_auth_token_with_jwt_enabled`
  (false), `complat_cursor_merge_web_enabled` (default false, true for the account; `loader.CommerceRoot` reads it for a
  `cursorOneTapMerge` with `email`, `sourceCursorUserId` and `legacyPrivacyAcknowledgementRequired`, next to a
  `CheckoutWelcomeCursorMerge` component and a `cursor_merge_slide` event; none of it in the script of b0a6ff7) and
  three `complat_replacement_upgrade_*_arm` (empty; read as the arm `replacementUpgrade`, one switch per platform);
  `xchat_grok_bots` default false → true; `subscriptions_upsells_home_sidebar_grok_bot_offer_black_friday` true for
  the account; no new translation string; six queryIds (`viewerQuery`, `contentPageQuery`,
  `useRedirectToGraduatedAccessQuery`, three BusinessInsights queries).
- 2026-11-25, by hand in a session with the maintainer ("いつもの保守"). The scheduled task failed on
  11-21 (once), 11-23, 11-24 and 11-25 within a second of its start: T3 shows "You've hit your Fable limit · resets Nov 28,
  11pm (Asia/Tokyo)"; the task's thread runs `claude-mythos-5-2`. Whether to move the task to another model is asked of
  the maintainer; until 11-28 it will keep failing.
- Nightlies: 11-22 23:05 UTC failed on 28049fb in one of its 130 calls, the second page (cursor) of `HomeTimeline`: a
  post's `limited_actions[].prompt` had `__typename: "BasicLimitedActionPrompt"` and no `cta_type` (the two validation
  errors of `CtaLimitedActionPrompt`; `headline` / `subtext` raised none). The cashtag failure of the day before did not
  recur in it. 11-23 and 11-24 23:05 UTC passed on 28049fb (130 calls each); why the cashtag post no longer fails is
  not checked (#150 is still needed for it). Diagnosis of the `BasicLimitedActionPrompt` answer on 11-25: seven single
  GETs (`HomeTimeline` page 1 to 5 by cursor, `HomeLatestTimeline` page 1, all 200, in
  `recordings/limited_2026-11-25/`) carry nine `CtaLimitedActionPrompt` (the positive control) and no
  `BasicLimitedActionPrompt`; they validate except the known `allowSpineClicks` (the venv's strict client is older than
  main's spec, which has it). The public scripts of build a4b9c7a: `main` maps both types in one function that reads
  `cta_type` only when present plus `headline` and `subtext`, and a Relay query in `ondemand.BusinessInsights` selects
  `BasicLimitedActionPrompt { headline subtext }` (`TimelineRichText`) next to `CtaLimitedActionPrompt { cta_type
  headline subtext }`; the old build's scripts have the same. Concluded: the answer is a member of the union that X
  already had, and the request is not off. Not established: a recorded answer with the shape (none of the sample has
  one, the nightly log holds no body), which posts get it, since when. So no spec PR; the nightly is green again.
- 11-25: merged as delegated twitter_openapi_python #90 (pydantic 2.14.4, ruff 0.17.6; lock only; master 75794d4).
  Checked locally on the branch: `uv sync --frozen`, `uv build`, `ruff check` at 362 findings as with master's lock, three
  e2e tests against X (`UserByScreenName`, `TweetDetail`) passed. No new alert, no issue or outside PR since 11-22, no
  failed workflow run other than that nightly, no release chain step due; satori, `@hono/vite-dev-server` and webdav
  have no new release. TwitterInternalAPIDocument #1151 stays held: `develop` has the web client's build a4b9c7a (11-24),
  the operations are 818 as on 9d554e5, `tiad_check.py` reports the same anomaly and `tiad_chunks.py` the same 110
  unregistered chunk ids. Since 9d554e5: `responsive_web_supervision_entrypoint_enabled` default true (no string or
  operation of that name), `responsive_web_profile_media_live_enabled` true for the account, nine queryIds of the
  BusinessInsights / live / video operations; X Pro caught up with the web client's changes of 11-21 and got `viewerQuery`.
- 2026-11-22, by the scheduled task. The nightly failed on 28049fb in two of its 128 calls, the first
  pages of `UserRepliesTimeline` and `UserTweetsAndReplies` of the placeholder's user: `Not defined:
  CashtagAttachment.to_timestamp_ms`. The fix is twitter-openapi #150 and a by-product of its sampling is #151, stacked
  on it (both merged on 11-29 after the LGTM, the point on that LGTM). Merged as delegated,
  each with a merge commit: twitter-snap #124 (`@oclif/plugin-help` 7.0.10, `@oclif/plugin-plugins` 7.0.17, puppeteer
  25.18.1) and #125 (biome 2.6.8, hono 4.13.19, vitest 5.1.1), both with `tests` green in all six jobs, #125 still
  mergeable after #124; on master 4de421e and 38c7e91 `tests`, `publish` (0.4.3 is on npm, nothing published) and the
  Docker build passed. No alert is new, twitter-snap's picomatch alert #234 is gone (the API answers 410, "withdrawn"),
  and the parents still do not reach the other fixes (satori 0.63.2, `@hono/vite-dev-server` 0.26.1, webdav 5.11.0).
  No issue or outside PR has moved since 11-02, every other workflow run since the run of 11-21 succeeded, and no
  release chain step is due. TwitterInternalAPIDocument #1151 is as it was: `develop` got two commits that move only
  `MetaData.json` (same build 9d554e5), `tiad_check.py` reports the same anomaly and `tiad_chunks.py` the same numbers.
- twitter-openapi #150 (b959e71 on 28049fb): `CashtagAttachment` gets the optional `candle_size` and `timeframe` (plain
  strings) and `from_timestamp_ms` and `to_timestamp_ms` (digit strings). Observed with the placeholder's requests: a
  post in the first page of the placeholder user's replies, there since his reply of 11-21 09:26 UTC (after the nightly
  of 11-21), carries `{rest_id: "$NVDA", size_variant: 1, timeframe: "1Y", candle_size: "1D", from_timestamp_ms,
  to_timestamp_ms}`, and `TweetResultByRestId` returns the same; the post that had `{rest_id}` in the strict run of
  11-20 still has it; 15 cashtag searches bring the sample to 64 attachments on 51 of 328 posts: 30 `{rest_id}`, 32
  with `size_variant: 0`, 2 with the four keys, the only ones with `size_variant: 1` (posts of 11-21 and 11-22). The
  public scripts of the web client's builds b0a6ff7 and 9d554e5 render an attachment with `size_variant === 1` as a
  chart from these four keys, and the composer sends them only together. Concluded: the request is not off and the
  sample is intact; the spec lacked the keys of an attachment with a chart range. Checked: one strict run on the branch
  (130 calls at 1.0, every answer 200, the chart attachment in one of them) and the offline set. Not checked: since
  when X returns the keys (no `size_variant: 1` older than 11-21 in the sample), `size_variant: 1` without them, other
  values, the page in the real browser (the samples left no question for it), the request side.
- twitter-openapi #151 (7c2abe4, stacked on #150): `TimelineSmartTag` in `TypeName`, `ContentItemType` and
  `ItemContentUnion`. Observed: the first page of each of the 12 cashtag searches opens with one such item (`active`,
  `restId`, `supportsOhlc`, `tradablePlatforms: []`, on `SPCX` also `themeOverride: "Dark"`), the 3 cursor pages have
  none; the strict client of #150 fails on those 12 answers; the web client's timeline parser has a case for the type
  that reads exactly these keys. Checked with the branch's client: the 12 answers and the offline set at 1.0. Not
  checked: a strict run (the day's run went to #150, and the harness sends no cashtag search), an item of
  `tradablePlatforms`, the type outside search, what the real browser sends for a cashtag search (the requests were the
  placeholder's with another `rawQuery`). Asked of the maintainer: whether this by-product goes into the spec, and the
  order of #150 / #151 and the client regenerations #89 / #183: proposed was the spec first and both regenerations
  moved onto the new spec commit afterwards, so that each package is released once (done on 11-29).
- TwitterInternalAPIDocument #1151 (Update Document) was open on an anomaly from 11-21 until its merge on 11-29 (the point on #1155). With the web
  client's build 9d554e5 (before: b0a6ff7) `docs/json/API.json` lost 10.6 % (481417 → 430261 bytes) and
  `docs/json/GraphQL.json` 47 of its 862 operations: 35 community ones (`CommunityByRestId`, `CommunitiesFetchOneQuery`,
  `JoinCommunity`, the timelines, the moderation and rule mutations), `GenerateDrmToken`, `useClientEducationFlagMutation`
  and ten more; three are new. X Pro's documents did not change. Observed with `tools/tiad_chunks.py` on the scripts the
  two document builds list (public CDN, no account): every one of the 47 names is in a listed script of the old build
  (the control); 45 are in none of the 555 listed scripts of the new build (`JoinCommunity` and `CreateCommunity` remain as
  strings in `main` and one shared chunk); for 33 of the 47, the module that required the operation's module in the old
  build (642549, 730518 or 236001) is still required by listed scripts of the new build, `bundle.Communities` among them,
  and defined in none; the new build's code loads 661 chunk ids of which no listed script registers 110 (old build: 604
  and 60). Concluded: those 33 are still in the web client, in a chunk the generator did not list, so the documents lost
  them and X did not; as a drift detector the documents are blind for them until then. In `bundle.Elections`
  `ElectionsTimelineIdFeedQuery` stands where `electionsTimelineIdFeedQuery` was (a rename by X). Unknown: the other 13
  (twelve operations that carry no module id in the documents, `CommunitiesFetchOneQuery` among them, and
  `CommunityEditQuestion`), whether moved or gone;
  why the list misses chunks and what the unlisted chunks contain (both established on 11-29, the point on #1155: chunks
  without a name; the 13 are in them too). Asked of the maintainer: merge #1151 as it is or hold it until
  the generator lists every chunk, and whether the sandbox should fix the generator (its code is changed only when
  asked; the first step would be one logged-in fetch of x.com/home for the chunk map).
- What #1151 shows of X (build 9d554e5, not merged): `palmLivenessHostCreateSessionMutation` and
  `palmLivenessHostConfirmSessionMutation` (`create_palm_liveness_web_session(mode, use_guest_id)` returning a session id
  and JSON; a Jetfuel system action `PALM_LIVENESS` next to the existing `face_liveness`, and beside its flow CSS
  classes prefixed `very-`); clipping of live broadcasts (six `live_clipping_*` switches: 5 to 60 seconds, attribution on,
  replay off, `live_clipping_lookback_sec` 0 where one predicate of the live bundle wants it above 0; new chunks
  `broadcastClipDialog` and `bundle.Live`);
  a Black Friday offer for "Grok Bot" in the home sidebar ('Get Grok Bot with X Premium', 'It finds the best price on
  your holiday shopping and buys it for you.', 'Get {months} months for {total}';
  `subscriptions_upsells_home_sidebar_grok_bot_offer_black_friday` false, `grok_xweb_bot_promotion_enabled` now in the
  web client's documents too); '{tradeLabel}, {tradeSponsoredLabel}'; `xchat_group_description_enabled` is gone; the
  defaults of `x_sports_post_context_min_spacing` / `..._same_game_min_spacing` follow the account's values of 11-20
  (25 → 5 and 10).
- Spec main is dd3c967: 0773fc8 plus the Dependabot merges of 11-21 (lock and workflows; 28049fb, the nightly of 11-21 ran on
  0773fc8) and of 11-29 (lock; 66c20fd), then #150, #151 and #153. twitter-openapi #147 (three commits on d31ab31) was merged on 11-20 after the LGTM, and `build`
  passed on main. The daily run had found that TwitterInternalAPIDocument
  listed another queryId than the placeholder for 56 of the spec's 117 GraphQL operations, 38 of them since the day after the recording of 11-05, and the maintainer ordered a
  re-recording ("しようか、暇だから時間かけて丁寧にやっていいよ"). Recorded on 11-20 with the relay's dump in the desktop's Chrome, 53 pages in 14 minutes,
  logged from the network side as well (`tools/wire_tee.mjs`): every catalog line has an identical request on the wire.
  42 entries change (40 new queryIds; `post_ctas_fetch_enabled` true in 40; two more features in the two community
  timelines), 34 were sent and stay, 41 were sent by no page. Typed from the recorded answers: five fields that only the
  recorded query versions return, each compared on one target with both queryIds (commit 2), and shapes that do not
  depend on the queryId (commit 3: `AboutProfile` of other accounts, `ProfileBio.with_held_scope`,
  `Tweet.conversation_control_details` on the sandbox's own posts, four fields of the community page seen on 16
  communities). Checked: one strict run on the branch (130 calls at 1.0, before `is_identity_verified` was added; its
  answers are at 1.0 with the final client), 595 of the 596 recorded answers, 16 control GETs, the stored sets. Not
  checked: the mutations, a second account, the wrappers' suites. The PR text has the numbers.
- Asked of the maintainer with #147 (11-20), no answer yet: a `record_actions.py` session for the mutations and the list
  dialogs (eleven entries no page sent still carry `post_ctas_fetch_enabled: false`, `CreateTweet` among them, and 16
  entries still have another queryId than TwitterInternalAPIDocument: `BirdwatchFetchContributorNotesSlice`,
  `BroadcastQuery`, `CommunityHashtagsTimeline`, `CreateTweet`, `DelegatedAccountListQuery`, `DmAllSearchSlice`,
  `Favoriters`, `ListCreationRecommendedUsers`, `ListEditRecommendedUsers`, `ListOwnerships`, `PremiumContentQuery`,
  `UserMedia`, `UserTweets`, `UserTweetsAndReplies`, `affiliatesQuery`, `useSubscriptionProductDetailsQuery`);
  `membersSliceTimeline_Query` is sent without `features` while its entry keeps one, and `ProfileSpotlightsQuery` has
  `features: {}` (the tool never removes, and removing changes the generated signature); `mode` of
  `conversation_control_details` as a string (as proposed) or an enum of the two recorded values; the affiliate label
  with a mention on the community page (one answer, not typed, `recordings/placeholder_2026-11-20/open_args.json`).
- Both clients were regenerated from 0773fc8 on 11-20 (since 11-29 from dd3c967, the point on the regenerations; merged on 11-30 after the LGTM):
  twitter_openapi_python #89 (generated 0.1.9, wrapper
  0.1.10) and twitter-openapi-typescript #183 (generated 0.1.10, wrapper 0.1.10 on `^0.1.10`). The generated diff is the
  eight models of #147, the new `ConversationControlDetails` and the defaults in the API docs; the wrappers change
  version, dependency and spec hash. Checked for each: four single e2e tests against X (`ViewerBadgeCounts`,
  `AboutAccountQuery`, `TweetDetail`, `CommunitiesFetchOneQuery`), the recorded answers of 11-20 parsed offline into the
  new fields, the builds, linters as on master (Python: identical output; TS: the counts #181 reported). Not checked: the
  rest of both suites. Whether twitter-snap gets a release with these clients is open: the earlier decision waits for
  a user-facing change, and this placeholder moves `TweetDetail` and the features of `TweetResultByRestId`, which
  twitter-snap calls.
- Not done: the relay's catalog (`packages/server/requests.ndjson`) can be refreshed from the same recording. The
  session's latest requests carry ids of other people's posts and communities, so the variables need a pass before
  anything is published, or a run of the dump with its own page list; the PR belongs to a day without a suite.
- Before #147 the spec was d31ab31 (#146, merged 11-18 after the LGTM; before it #145, 37b4afd). The `AudioSpaceById` sample is a
  Binance space of 2025-10-09 that the real Chrome still shows (`1yNGabwXqXnJj`; the four spaces X's own accounts link no
  longer resolve, Elon Musk's accounts link none), `AudioSpaceMetadata.title` and `tweet_results` are optional (absent in 2
  and 1 of 24 spaces), `AudioSpace.metadata` / `participants` are required as before #145, `TimelineRichTextCashtag` is in
  `BirdwatchEntityRef.type` (a Community Note subtitle in `BirdwatchFetchGlobalTimeline`), `TweetSportsCompetitor.score` is
  optional instead of nullable (absent before the game; #140 had typed it from the log alone). Checked: one strict run on
  37b4afd (130 calls at 1.0); for #146 the saved space answers (the 25 with `metadata` at 1.0, the 10 without fail, as
  intended) and a live GET of the new sample at 1.0, no strict run of its own (it touches only the `AudioSpace*` schemas
  and the sample). The nightlies of 11-18 .. 11-20 ran on d31ab31 and passed.
- What happened around the space (11-17, 11-18): #145 made `metadata` / `participants` optional after one response and a
  guess of mine, and the maintainer approved it without that being visible; the rules that came out of it are in `CLAUDE.md`
  (Delivery rules, zero-tolerance) and in Routine. Examined afterwards: `metadata` is not gone. The old sample's id no longer
  resolves (it still answered in the nightly of 11-16), and the answer with only `is_subscribed` is the one for any id that
  resolves to no space; why a space stops resolving is unknown, and so is how long the new sample lasts. The maintainer
  chose required once it was looked up that the web client treats that answer as a failure (its error sheet is a branch on
  the space's error flag in `bundle.AudioSpacePeek`, no exception): a generated client failing on it is the same behaviour,
  and a sample that stops resolving turns the nightly red. Numbers and facts in REFERENCE, "X behaviour". Not sampled:
  scheduled or cancelled spaces, a second logged-in account.
- The answers are in `recordings/spaces_2026-11-17/` (35 files). `validate_args.json` lists the 25 with `metadata`, all at
  1.0 on d31ab31; the 10 that resolve to no space fail there as intended and are listed in `unresolved_args.json` next to
  them. The console recording of the two Chrome pages and its script are in `recordings/spaces_2026-11-18/`.
- Both clients are regenerated from d31ab31 and published (11-18, after the LGTM): twitter_openapi_python #88 (master
  afabd8a; PyPI generated 0.1.8 / wrapper 0.1.9, seen on PyPI) and twitter-openapi-typescript #181 (master 25f4312; npm
  generated 0.1.9 / wrapper 0.1.9, both seen on the registry; the wrapper appeared in the packument a few minutes after
  the publish run). The generated diff is three models (`AudioSpaceMetadata`, `BirdwatchEntityRef`, `TweetSportsCompetitor`) and the
  sample id; the wrappers changed version, dependency, spec hash and the id in the space test, which reads
  `metadata.title` and so fails when the sample dies. Checked before the merge: the space e2e test of each wrapper against
  X, the builds, linters as on master. Not checked: the Birdwatch e2e tests again (passed 11-17 on byte-identical model
  files), the rest of both suites.
- The rest of that chain was merged on 11-18 after the LGTM, none of it releasing a package: twitter-openapi-typescript
  #182 (master 2e29867: the wrapper's lockfile on generated 0.1.9; the publish run found both versions on npm and published
  nothing), twitter-snap #123 (master d2566ad: `package.json` and lockfile on both clients 0.1.9; the publish run found
  0.4.3 on npm, the Docker build passed) and private_bot #12 (master aac51dc: the same bump; the Docker build passed).
  twitter-snap's `tests` run on d2566ad failed in one of six jobs (ubuntu, lts/-1) on the pixiv test
  `single_illust_to_image` alone (no output file, `ENOENT`; the 19 Twitter tests of that job passed) and passed on the
  rerun of that job; why the first attempt produced no file is unknown.
- No twitter-snap release for clients 0.1.9: none of twitter-snap, twitter-snap-api and private_bot reads a field that
  changed (grep over their `src`), and the placeholder of d31ab31 differs from the one of 6c4914f only in the space sample
  id. Asked whether to release anyway, the maintainer left it to the sandbox (11-19, "either is fine"): decided against, the
  bumps go out with the next user-facing change, and until then twitter-snap-api has nothing to bump.
- Seen on the way, nothing done: the web client sends `post_ctas_fetch_enabled: true` with `AudioSpaceById` where the
  placeholder (features recorded 11-05) has `false`; query id, variables and the other 41 features are the same.
- The home volume was replaced after the previous push (15:37 JST) and set up again from this repository within the hour. Tried
  in the new home: every line bootstrap prints, the spec build, strict client generation and install, `tools/graphql_get.py
  UserByScreenName` (200, no errors: the account is not locked and X is reached directly), `tools/validate_dumps.py` on that response
  (1.0), a Playwright Chromium launch on a blank page, twitter-snap `pnpm install` + `pnpm build` and one guest render,
  twitter-snap-api `pnpm build` + `pnpm test` (it renders with the cookie session), nvenc encoding, decrypting both secrets,
  pushing this repository, opening and merging a PR, and on 11-17 a strict run from a fresh checkout, both client
  regenerations, single e2e tests of both wrappers and Playwright page views of x.com with the cookie session (no clicks), in
  the bundled Chromium and in the desktop's Google Chrome.
  On 11-20 the relay's `pnpm install` and its dump in the desktop's Chrome (in the daily run's worktree; the workspace's
  relay checkout has no `node_modules`).
  Not tried here yet: a Playwright script that acts on X, the relay itself
  (`tools/relay_local`), a whole e2e suite of a wrapper, a commit touching a workflow file (the token has no `workflow` scope;
  merging a Dependabot PR that changes workflows went through on 11-21; on 11-22 the token's scopes included `workflow`).
- There is no `tools/out/` or `screenshot/` and no spec worktree; the maintainer left the earlier recordings behind on
  purpose (2026-11-16). `recordings/` holds the space answers of 11-17 and 11-18, `placeholder_2026-11-20/` (the dump's
  `requests.ndjson` and `responses/`, the tee's `wire.ndjson` and 680 `wire_responses/`, 16 `controls/`),
  `cache_raw_2026-11-17/` (the strict run of 11-17, on the previous queryIds), `cache_raw_2026-11-20/` (the strict run
  on #147), `cashtag_2026-11-22/` (the 18 GETs of the diagnosis for #150) and `cache_raw_2026-11-22/` (the strict run on
  #150), `limited_2026-11-25/` (six answers of that day's GETs), `message_prompt_2026-11-29/` (the six GETs of the diagnosis
  for #153), `cache_raw_2026-11-29/` (the strict run on #153) and `tiad_chunkmap_2026-11-29/` (the logged-in pages of
  x.com/home and pro.x.com as the document generator fetches them, and the web page's chunk maps). `validate_args.json`
  lists 1156 answers, all at 1.0 with the strict client of dd3c967: 1010 of 11-22, 134 of 11-29 and the 12 first pages
  of the cashtag searches. Listed next to their files instead (`unresolved_args.json`, `open_args.json`): the answers
  that do not validate.
- Nightly green 2026-11-12 .. 11-16 on spec main e48c4bd (6c4914f plus lockfile / CI-only commits; the published clients pin
  6c4914f), failed 11-17 on two calls (#145), green 11-18 .. 11-20 on d31ab31 and 11-21 on 0773fc8, failed 11-22 on 28049fb on two calls (#150) and 11-23 on one (`BasicLimitedActionPrompt`, no PR), green 11-24 .. 11-26, failed 11-27 .. 11-29 on one call (#153, merged 11-29), green 11-30 .. 12-02 on dd3c967, no run on 12-03 (GitHub's schedule, the first point).
  The "Review your email" half cover that broke 11-08 .. 11-11 is typed (#141); it may return until someone confirms the email on
  the account (x.com/settings/email).
- Published: PyPI generated 0.1.9 / wrapper 0.1.10; npm generated 0.1.10 / wrapper 0.1.10 (generated 0.1.7 on npm is a dud without `dist/`);
  twitter-snap 0.4.3 (npm + ghcr: resvg-js rasterizer, satori 0.63 with the border-box wrapper, Biome 2.6); twitter-snap-api main
  8b63e01 on twitter-snap 0.4.3 (Docker green; the maintainer pulls the image); private_bot master aac51dc on clients 0.1.9;
  relay 0.4.3 / dashboard 0.2.3 / mcp 0.4.2. twitter-snap master a6eec0c is ahead of 0.4.3 by dependency bumps only (puppeteer
  25.18.1, the oclif plugins, hono, vite, biome, vitest, glob, cross-spawn, both clients 0.1.9); no release needed until something user-facing lands.
- Open PRs in the maintained repos: twitter-openapi-typescript #186, twitter-snap #128 and #130, private_bot #13 (and Dependabot's ten old ones in the six repositories added on 12-02, the point on them). Account use since 11-13:
  the nightlies (the daily runs of 12-01, 12-02 and 12-03 used nothing), plus on 11-30 after the LGTM one single e2e test of the TS wrapper (`getHomeLatestTimeline`) and one
  cookie-session render of twitter-snap (the daily run itself used nothing), on 11-29 six single GETs within twenty minutes (`HomeLatestTimeline` three times, `HomeTimeline`,
  `BirdwatchFetchGlobalTimeline`, `UserSuperFollowTweets`), one strict run and three single e2e tests of the TS wrapper,
  then with the maintainer present one page GET each of x.com/home and pro.x.com, the single `HomeLatestTimeline`
  e2e test in each wrapper and one run of the document generator started by hand (every answer 200, no lock), on 11-25 seven single GETs and three e2e tests (above), on 11-16 twelve single GETs (`UserByScreenName`, `TweetResultByRestId`) and one twitter-snap-api test run
  (three renders with the cookie session), on 11-17 two single GETs (`AudioSpaceById`, `BirdwatchFetchGlobalTimeline`), one
  strict run and four single e2e tests (the space and the Birdwatch timeline in each wrapper), then with the maintainer
  present nine `SearchTimeline` and 39 `AudioSpaceById` GETs and four page views of space pages (every answer 200, no lock),
  on 11-18 (JST, before the nightly) with the maintainer present two page views of space pages, one `AudioSpaceById` GET and
  the space e2e test of each wrapper (all answered); the daily runs of 11-18 .. 11-20 used nothing; on 11-20 after the
  daily run, on the maintainer's order, one recording session (53 page views with their tabs and no click that changes
  anything; what the web client writes by itself on such pages went out: notifications marked as seen, one
  `PutClientEducationFlag`, the push permission state of the new browser), 19 single GETs (`UserByScreenName` three times, the controls of #147) and one strict run (every answer 200
  except the session's seven 403 of `UsersByRestIds` and nine 429 at its end; `UserByScreenName` answered 200 without
  errors afterwards), and after the LGTM of #147 four single e2e tests in each wrapper and one more `UserByScreenName`
  GET (200, no errors); the daily run of 11-21 used nothing; the daily run of 11-22 used 18 single GETs within ten
  minutes (`UserRepliesTimeline`, two `TweetResultByRestId`, 15 `SearchTimeline`) and one strict run five minutes
  later (every answer 200, no lock).
- Alerts that stay open: fflate 0.7.3 pinned by satori up to 0.63.2 (twitter-snap, twitter-snap-api; 0.64.1 has 0.7.5, and
  what holds the bump is the point on satori above); glob and minimatch 11 in the relay (the point on the new alerts);
  and because no release of the parent reaches the fix (`@hono/vite-dev-server` 0.26.1 and webdav 5.11.0 are still the
  newest on 12-03): minimatch 9.0.9 and `@hono/node-server` 1.19 under the newest `@hono/vite-dev-server`, dev only (twitter-snap);
  minimatch 9.0.9 under the newest webdav (private_bot); soupsieve, see the next point. twitter-snap's picomatch alert
  (#234, on an advisory GitHub withdrew on 11-18) no longer exists since 11-22.
- Open for the maintainer: `npm deprecate twitter-openapi-typescript-generated@0.1.7`; `requires-python >= 3.11.5` in twitter-openapi and
  twitter_openapi_python (the soupsieve alert may stay open while the locks keep 2.10 for older Pythons); the leftover branch
  `fix/ffmpeg-timeout-seconds` in twitter-snap-api (closed #19, the sandbox cannot delete unmerged branches); twitter-snap-api's
  `Failed to get snapshot` hides twitter-snap's reason (deleted post, age restriction) — proposed to carry the error text into the
  API message, not done.
- Raised, no decision (the REST transaction id is in #189 / #92 since 12-04): whether to answer and close
  twitter-openapi #131; the GET form of `HomeTimeline` still carries `seenTweetIds` (the frontend sends them only by POST); 18 placeholder
  operations the browser session did not send (listed in #139); an upstream FFmpeg report of the aac `nmr` hang.
- Waiting on the maintainer: a poll-with-image post URL to check twitter-snap's poll rendering.
- Backlog: `snap_tweet` MCP tool (home undecided), spec candidates from the relay catalog (recording only on instruction).
- The render compare kit is tracked in `tools/og_compare/` (`render.sh`, `compare.cjs`, `montage.cjs`, public sample URLs): render
  master and the branch into two directories and diff.
