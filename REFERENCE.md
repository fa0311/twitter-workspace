# Twitter ecosystem reference

Facts that are not derivable from the repos or the web. History and PR numbers are in git; the current state is in `HANDOVER.md`.

## Sandbox
- Everything runs as `kasm-user`, who owns the workspace; `sudo` needs no password. What the image ships and what lives in the
  home volume is in `HANDOVER.md`.
- The desktop has a real Google Chrome (`/usr/bin/google-chrome`, display `:1`). Playwright from the spec venv drives it with
  `chromium.launch(channel="chrome", headless=False)` and `DISPLAY=:1`; a fresh context with the cookies of `cookie.json`
  (mapped as in `tools/record_pages.py`) is the sandbox session in the real browser, and x.com loads logged in (2026-11-17).
  The profile of the Chrome that is already open on the desktop is left alone: whose sessions it holds was never looked at.
  A page's own requests and answers come from `page.on("response")`; crop a screenshot to the dialog, the timeline behind it
  shows other people's posts.
- A `cd` in one Bash call moves the working directory of the following ones: use absolute paths and `git -C`. `pkill -f` matches
  the calling shell; kill by pid.
- The shell is zsh: an unquoted `$var` is not word-split, an unmatched glob such as `--include=*.ts` aborts the command, `=word` is
  expanded; quote globs, use arrays or `${=var}`. `path` is `PATH` as an array: `while read sha path` empties it
  (`command not found: git`).
- The GPG key is passphrase-protected and the agent never has it cached: plain `gpg` hangs waiting for the passphrase, with
  `--batch` too. `/usr/local/bin/git-gpg` is `gpg --batch --pinentry-mode loopback` with the passphrase from
  `GPG_PASSPHRASE`; git calls it by itself, and it takes any other gpg arguments (`git-gpg -bsau <key>`, `git-gpg -d <file>`).
- twitter-secrets is encrypted to that PGP key and to the CI age key, so no age key is needed here: `SOPS_GPG_EXEC=/usr/local/bin/git-gpg
  sops decrypt --extract '["proxy_list"]' twitter-secrets/secrets.enc.yaml` (same for `cookie_json`). The CI age key, for a repository
  that needs `SOPS_AGE_KEY`, is `git-gpg -d twitter-secrets/keys-ci-age.txt.gpg`.
- The sandbox reaches X directly. GitHub-hosted runners get a Cloudflare challenge, so CI goes through the maintainer's HTTP CONNECT
  proxies (`proxy_list`, fastest first; exits fluctuate, so reruns are legitimate). Chromium only authenticates against HTTP proxies.
- Only the image's Node 26 is installed; another version for local reproduction is the nodejs.org tarball unpacked under
  `~/.local/node-versions/`. Playwright's Chromium download works on Ubuntu 26.04 without `--with-deps`; `uv pip install` needs
  the venv that the first `uv run` creates. `EACCES` from npm means `~/.npm` is owned by root (bootstrap hands it back). apt needs
  `sudo apt-get update` first: the image ships no package lists.

## GitHub and CI
- PRs based on each other became a GitHub stack by themselves (twitter-snap #145 / #146, 2026-12-23): `gh pr merge` and changing the base are
  refused. `gh api -X PUT repos/<repo>/pulls/<top>/merge-async -f merge_method=merge` merges the PR and every open one below it (one merge
  commit each); the result is at `.../merge-async/<details.uuid>`.
- Delete a head branch only after the merge response says `"merged":true` and `gh pr list --base <branch>` is empty: during a GitHub
  outage an empty API body once led to deleting the branch of an unmerged PR, which closes it (recovery: push the commit back as the
  branch, reopen, merge). Check githubstatus.com when API answers look odd. A dropped push event is restarted with
  `gh workflow run <file> --ref <branch>` where the workflow has `workflow_dispatch`.
- `gh pr merge --delete-branch` closes every open PR based on the deleted branch, and the base of a closed PR cannot be changed.
  Retarget the children first (`gh api -X PATCH repos/<r>/pulls/<n> -f base=<new>`) and merge bottom-up into the default branch;
  recovery is `git push origin <sha>:refs/heads/<name>`, `gh pr reopen`, then the PATCH. A grouped Dependabot PR that fails is
  superseded by an own PR with the same bumps.
- Scheduled runs can stay out in every repository of the account while GitHub's status page is green and a
  `workflow_dispatch` run starts and passes (2026-12-03, from 12-02 20:39 UTC on, after an Actions incident that GitHub
  closed at 20:51 UTC; the cause is unknown). What shows it: `gh api 'repos/<r>/actions/runs?event=schedule&per_page=3'`
  per repository, next to the same call on a large public repository (home-assistant/core has scheduled runs every
  hour). A workflow GitHub switched off is `disabled_inactivity` in `gh workflow list --all`.
- `gh pr edit` asks GraphQL for a field that needs `read:org` and fails on this token: a PR description is changed with
  `gh api -X PATCH repos/<r>/pulls/<n> -F body=@<file>`.
- The token cannot transfer issues: open a copy in the target repo and close the original with "Moved to …". Workflows that record
  from X or run as guest are `workflow_dispatch` only.
- The sandbox's auto-mode classifier refuses a merge it sees as unreviewed: say in the command description that the PR was LGTM'd or
  that Dependabot is delegated. It also refuses to delete unmerged branches.
- Publishing is automatic on push to the default branch (PyPI / npm trusted publishing, ghcr). twitter-snap publishes only when
  `package.json`'s version is not on npm yet; its Docker image builds on every master push. twitter-snap-api, private_bot, -discord and
  -bookmarklet build Docker on push to the default branch and have no PR checks. The TS / Python wrappers and TIAD have no PR CI either;
  twitter-openapi and twitter-snap do.
- twitter-openapi's PR check is `build` (`tools/build.py` and the three generators); its live test runs on a PR only when the PR
  is labeled. The relay's `test` runs on `pull_request` and on pushes to `main`: a branch pushed without a PR logs in nowhere.
- Stacked PRs get no CI in twitter-snap (`pull_request` against master only; retargeting does not trigger it): `gh workflow run
  test.yml --ref <branch>` or push a commit.
- Dependabot: `groups` are configured everywhere; version updates are off in the relay, twitter-snap-api and private_bot (every relay
  CI run logs in to X). Security updates of nested packages fail with `security_update_not_possible` when the parent's range does not
  reach the fix, and for every locked version of a package at once: with minimatch locked at 5.1.9, 9.0.9 and 11.0.5 the run gave up
  over 5.1.9 and left 11.0.5 alone although its parents allow the fix (twitter-snap, 2026-12-01). The run's log
  (`gh api repos/<r>/actions/runs/<id>/logs`, a zip) names the version it stopped at. Alerts for advisories that were a day old
  opened only 25 minutes after a push to the default branch (twitter-snap, 2026-12-02; other repositories locking the same
  versions had none yet), and Dependabot's run followed within seconds: look at the alerts again at the end of a run.
  Manual fix inside ranges: `pnpm update <pkg> --no-save` (`-r --depth 99` in a workspace); for a package that is also a
  direct dependency, add a temporary `overrides` entry, install, remove it, install again. Alerts: `gh api repos/fa0311/<repo>/dependabot/alerts`.
- pnpm 12 in CI: every dependency with a build script needs an `allowBuilds` entry in `pnpm-workspace.yaml`; Dockerfiles must copy
  `pnpm-workspace.yaml`; a lockfile from an older 12.x breaks `--frozen-lockfile` (`pnpm install --lockfile-only` with the pinned pnpm).
  Check with `CI=true pnpm install --frozen-lockfile` before pushing. pnpm holds back a release younger than its minimum
  release age without failing: `pnpm add` of one installs it and writes `<name>@<version>` into `minimumReleaseAgeExclude`
  of `pnpm-workspace.yaml` (seen on 2026-12-01 with a release 12 hours old). A bump that changes that file is too early.
  The age is pnpm's default (twitter-snap and the relay set no `minimumReleaseAge`); seen held back at 12 and 17 hours, let through at
  33 and 36 hours, and a range then resolves to the newest release that is old enough (`^0.64.2` gave 0.64.2 while
  0.64.3 was 17 hours old). Dependabot's updater runs `pnpm update` with `--config.minimum-release-age=0` (its log of
  2026-12-02), so its PRs are not held to that age.
- `node:26` images do not ship corepack: `npm install -g corepack && corepack enable` in every Dockerfile; the pnpm version comes from
  `packageManager`.
- Windows runners check out CRLF: repos with biome need `.gitattributes` (`* text=auto eol=lf`, `*.cmd text eol=crlf`). Biome 2.6
  formats YAML (double quotes by default: `yaml.formatter.quoteStyle: single`) and Markdown too.
- ffmpeg in CI: johnvansickle static builds (`FedericoCarboni/setup-ffmpeg@v3`) segfault on https input; BtbN builds
  (`AnimMouse/setup-ffmpeg@v1`) and apt ffmpeg work. BtbN `ffmpeg-master-latest` is not for production images: its aac `nmr` coder looped
  forever on some 48 kHz audio in Nov 2026 (stuck at `frame=0`, ignores SIGTERM); pin release lines. `latest` keeps only the newest
  two release lines (on 2026-12-03 n9.0 was replaced by n9.1 and `build.sh` got a 404), so a build failing in `Run Build Script`
  means the pinned line is gone. The post that hung in November is labeled adult content now (`TweetDetail` gives no data with the
  sandbox account) and is no sample any more.
- pngjs on Node 25+: `PNG.sync.read` throws (`Inflate` without `new`); use `new PNG().parse(buffer, cb)`.

## X behaviour
- New GraphQL query versions have no `User.legacy`; old queryIds keep returning it and keep working for a while (stale ids are a quiet
  drift, not an outage). X often returns complete data next to partial `errors`; the harness logs these as warnings.
- Logged-out x.com is static HTML with no scripts; guest-token GraphQL still works. `UserByRestId` / `UsersByRestIds` are 403 for
  non-browser clients, and the two `UsersByRestIds` requests of a space page were 403 in the real Chrome driven by Playwright
  as well (2026-11-18, console). Other users' likes are empty. Every list answers `ListByRestId` with a partial `BadRequestError` (harness skips it).
- A field can belong to a query version: on 2026-11-20 the same target answered without `BadgeCounts.grok_bot_*`,
  `AboutProfile.created_country_accurate`, `verification_info.is_identity_verified` and `allowSpineClicks` on home timeline ads
  with the previous queryId and with them on the recorded one, while `ProfileBio.with_held_scope` and
  `Tweet.conversation_control_details` came with both. Compare both ids on one target before naming the cause.
- The web client sent one value per feature switch in every operation of a session (64 keys, 2026-11-20). New query versions
  arrive in batches: 36 of the spec's operations changed the day after the recording of 2026-11-05. TwitterInternalAPIDocument's
  `docs/json` listed the queryId the real Chrome sent for each of the 76 placeholder operations seen on 2026-11-20.
- Profile pages, the own one included, send `UserOriginalsTimeline` / `UserRepliesTimeline` / `UserRepostsTimeline` /
  `UserVideoTimeline`, not `UserTweets` / `UserTweetsAndReplies` / `UserMedia`; `/<org>/affiliates` sends
  `UserBusinessProfileTeamTimeline`, not `affiliatesQuery`; `/i/bookmarks` lands on `/i/history` and `{me}/likes` on
  `/i/history/likes` (2026-11-20).
- Two frontends: logged-out `x.com/home` lands on the new x-web app (`abs.twimg.com/x-web/...`, Rolldown build); `x.com/i/jf/` and the
  logged-in `/home` are the responsive-web shell (inline webpack runtime, `loading-x-anim` frames). Both hash
  `METHOD!path!time` + `obfiowerehiring` + animationKey for `x-client-transaction-id`, with the URL pathname as is. X does not reject a
  missing or wrong transaction id on `UserByScreenName`, so "the API accepted it" proves nothing; compare against the frontend's own
  headers. The animation key takes four byte indices of the verification value; they differ between the two frontends (2026-12-22:
  x-web 11 / 3, 28, 41, found by search over 12 pages; responsive-web 34 / 15, 1, 3, read from its `ondemand.s` script; the
  generater's key equals the web client's on a logged-in page too, 2026-12-23). `ondemand.s` is registered under a numeric chunk id
  (`<id>:"ondemand.s"` in the page), and X's webpack runtime defines exports as `["name", 0, value]` or `["name", getter]`.
  The bundle defines operations as `queryId/operationName` literals and as Relay `params:{id,name}` objects; TIAD parses only
  the former, so "gone from TIAD" never means gone.
- Every POST / PUT the web app sends under `/i/api/1.1/` and `/i/api/2/` carries `x-client-transaction-id`, the hashed path being the
  pathname (`friendships/create.json`, `friendships/destroy.json`, `timeline/feedback.json` and its Undo, 2026-12-04). On a creator's
  profile (@elonmusk) a follow opens a Subscribe dialog, `[data-testid="<id>-unfollow"]` is the Subscribe button, and unfollow is the
  `Unfollow @<name>` icon followed by its menu item (`tools/record_actions.py`).
- The web app sends REST under `/i/api/1.1/...`; `HomeTimeline` is GET at launch and POST once `seenTweetIds` / a cursor is sent;
  mutations no longer send `dark_request`. "Not interested in this post" is `POST /i/api/2/timeline/feedback.json` with the query of the
  timeline's `feedbackUrl` and a form body `feedback_type=…&undo=false` (Undo: `undo=true`). `live_pipeline/update_subscriptions` lives
  on `api.x.com` and needs the `livepipeline-session` of the open `live_pipeline/events` stream.
- Translation: the web client sends no request for posts; `TweetDetail` / `TweetResultByRestId` carry
  `grok_translated_post_with_availability`, keyed by the request header `x-twitter-client-language` (same language → `is_translatable:
  false`; replies are often `is_available: false` until someone clicks on x.com). With @ptcpz3 on 2026-12-23
  and `ja`, Korean posts of Tesla Korea were all available, English ones (timelines of SpaceX, Tesla, Elon Musk) none; one of them was not in
  `ko` either. Cause unknown (the account's language is a candidate, not checked). The translated text of a long post
  (`note_tweet`) lacked the post's URL in 3 of 3 samples, that of a normal one kept it (1 of 1).
  satori puts the baseline of a box at `ascent + (line height - ascent - descent) / 2` of its font, so characters in flex items of their own need
  a strut (twitter-snap #147). On-demand `POST /2/grok/translation.json` is an NDJSON
  stream without content-type, not consumable by the generated clients, so it is not in the spec; twitter-snap takes `--translate <lang>`
  and sets the header itself.
- Typing-triggered operations are reachable via URLs (`/i/lists/search?q=`, `/i/communities/suggested?q=`); bookmarks search needs its
  own button. Setting an X Chat passcode is forbidden.
- Rate limits per 15 minutes vary by an order of magnitude between operations (search is the scarce one); read `x-rate-limit-*`.
  `ViewerBadgeCounts` and `CreatorStudioTabBarItemQuery` go out on every page load: 53 page loads with their tabs in 14 minutes
  ended in 429 for both during the last minute; twelve minutes later a strict run got 200 for both.
- Lock: GraphQL answers 200 with data plus `errors[].code 326` and `bounce_location: …/account/access`; web pages redirect to
  `/account/access` behind a Cloudflare challenge; the relay's CI login times out after 120 s. Triggers so far: sweeps, several suites
  in a day, relay CI logins (3 per push / merge; six logins within an hour and about twelve in a morning were each enough). After the maintainer clears it and the session changed, the fresh export goes into
  the sops secret (`cookie_json`, recipe in twitter-secrets' README); delete the workspace's `cookie.json` and rerun bootstrap.
- `AudioSpaceById` answers 200 without `errors` and with only `is_subscribed` (47 bytes; `"audioSpace": {}` with a guest token)
  for an id that resolves to no space: a made-up id, an id cut short, a space that stopped resolving. The web client then shows
  "Something went wrong. Please try again later."; for a space that resolves it shows the card without joining (ended: "Play
  recording"). That message is a branch of its own in `bundle.AudioSpacePeek` (`if (is.error) return` a sheet with a
  headline and a close button, before the card is built), and the real Chrome logged no uncaught exception and no console
  error that a resolving space did not log as well (2026-11-18); how the answer turns into `is.error` was not read. On 2026-11-17, of 34 ids from posts, 24 answered with `metadata` and `participants` (running and ended, with and
  without replay, two of them also with a guest token: `api.x.com/graphql/<queryId>/AudioSpaceById`, `x-guest-token`, no
  cookie) and 10 did not resolve: all 22 of the last 31 days answered, of the 12 others two (2026-10-10, a Binance space of
  2025-10-09); the four that X's own accounts link (2025) are among the gone, as is the sample recorded on 10-17, which still
  answered in the nightly of 11-16. Why a space stops resolving is unknown. In the 24, `title` was absent in 2 and
  `tweet_results` in 1; `sharings` came only with `isMetatagsQuery: false` (the web client asks twice, false then true).
  Every space id in posts of 10-09 .. 10-19 has 13 characters and every one in posts of 11-15 .. 11-17 has 14; a pattern for 13
  cuts a new id into one that does not exist, which looks exactly like a space that no longer resolves.
- Control samples for an operation come from a search: `tools/graphql_get.py SearchTimeline '{"rawQuery": "filter:spaces",
  "product": "Latest"}'` with `DUMP_TO` (the newest posts linked running spaces; `min_faves:` and `since:` / `until:` reach older
  ones), the ids from `i/spaces/<id>` in the dump, then `graphql_get.py AudioSpaceById '{"id": "<id>"}'` with `DUMP_TO` and
  `validate_dumps.py`. Print shapes and counts only: the dumps carry other people's posts and names.
- Cashtag attachments (`Tweet.cashtag_attachments`): the list is empty on most posts. Of 64 items sampled on 2026-11-22,
  30 were `{rest_id}` (`$TSLA`, `bitcoin:native`, `solana:<address>`), 32 had `size_variant: 0` as well, and 2 had
  `size_variant: 1` with a chart range (`timeframe`, `candle_size`, `from_timestamp_ms`, `to_timestamp_ms`). The web client
  renders `size_variant === 1` as a chart from those four keys, anything else as the ticker card, and its composer sends
  the four only together. The first page of a cashtag search (`rawQuery: "$TSLA"`) opens with a `TimelineSmartTag` item
  (the ticker card; cursor pages have none). Such searches are the control sample for anything on a cashtag post: 20
  posts a page, the next page with `"cursor": "<value of the Bottom cursor>"`, counted with `tools/key_shapes.py`.
- Message prompts (`TimelineMessagePrompt`): the web client parses `content` in one branch per `contentType`
  (`TimelineInlinePrompt`, `TimelineCompactPrompt`, `TimelineHeaderImagePrompt`, `TimelineLargePrompt`,
  `TimelineOcfInlinePrompt`); the header image prompt has `optionalHeaderText` where the others have `headerText`. The
  controls that every strict run returns are the header and footer of `BirdwatchFetchGlobalTimeline` and the prompt of
  `UserSuperFollowTweets`. A targeted offer at the top of `HomeLatestTimeline` (entry id `flip-prompt-message-…`) is
  not in every answer: on 2026-11-29 one GET had it and the three answers of the next twenty minutes did not, while
  the nightlies of three days in a row each had it; what decides is unknown. The single GET that reproduces a failure
  therefore comes before anything else and its dump is the evidence: the strict run may not see the item again.
- Media: pbs.twimg.com serves every photo at `?name=orig` (`format=jpg&name=4096x4096` is 404 for some) and keeps serving media of
  deleted posts for a while. Posts can carry ~20 photos. Age-restricted posts give guests a `TweetTombstone`.
- A post X does not show (2026-12-23): `TweetResultByRestId` answers `TweetUnavailable` with `reason` (`Protected`, `Suspended`), the same
  logged in and as guest; one that does not exist answers `tweetResult: {}`. `TweetDetail` answers a `TweetTombstone` with a text,
  or an empty result. For an age-restricted post a guest gets the tombstone from `TweetResultByRestId`, with X's text.

## twitter-openapi (spec)
- Build: `uv run python tools/build.py`; generate the strict Python client with `openapi-generator-cli.jar` 7.26.0
  (`java -jar openapi-generator-cli.jar generate -c test/python/openapi-generator-config.yaml -g python`, then `uv pip install
  ./python_generated`; the jar and the output are ignored, `uv run` keeps the installed client); strict harness `STRICT_MODE=True ERROR_UNCATCHED=False CUESOR_TEST_COUNT=2 uv run python
  test/python/test_serialize.py` calls every GET operation of every API class with the placeholder values and raises `Not defined:
  Model.field` / enum errors. PostApi is never executed: mutations are validated from recorded dumps (`tools/validate_dumps.py`).
- Placeholder keys resolve case-insensitively; `cache/*.json` holds `{raw, type}` of every response of a run.
- Offline check before any PR: every file in `recordings/validate_args.json` at match rate exactly 1.0 via `tools/validate_dumps.py`;
  add every new recording there.
- Generated `from_dict` reads every key with `obj.get`, so `required` + `nullable` silently accepts absence; model an absent field as
  optional non-nullable. The nightly's log cannot tell the two apart (`input_value=None` for a missing key and for a `null`): fetch
  the raw with `tools/graphql_get.py` (`DUMP_TO`) before typing. A match rate above 1.0 is such an absent key typed nullable; the
  harness fails only below 1.
- The harness's comparison accepts `false`, `[]`, `{}` and `null` where the model has no field, so a new field with such a value
  passes the nightly (`allowSpineClicks: false`, `is_identity_verified: false` on 2026-11-20); `tools/validate_recorded.py` lists
  them. A field that only a newer query version returns is typed optional: answers of the earlier version stay in the offline set.
- `dist/` is committed with the source in every spec commit (`git rebase -x 'uv run python tools/build.py >/dev/null 2>&1 && git
  add dist && git commit -q --amend --no-edit' origin/main` rebuilds it inside each commit of a series).
- Conventions: `src/openapi/paths/*.yaml` hold paths and their response schemas, shared objects live in `src/openapi/schemas/*.yaml`,
  `__typename` values must be in `schemas/typename.yaml`, tags map to generated API classes, hooks inject the placeholder parameters at
  build time. Schema sharing only for the same backend object under the same key; a look-alike site gets its own type. Enum vs string
  per `CONTRIBUTING.md`. An operation is POST wherever the frontend was recorded sending POST.
- Placeholder: values only from recordings of the real web client (relay catalog `requests.ndjson` applied with
  `tools/update_placeholder.py <file|url>`, the relay's `twitter-api-safe-dump --cookies`, a HAR; recipe in `tools/README.md`,
  "Re-recording the placeholder"). It has 117 GraphQL entries, 86 of them with a spec path; the tool overwrites `features` /
  `fieldToggles` only when the request carries them and never removes one. Sample values are elonmusk /
  44196397 / 1349129669258448897; viewer-bound entries are recorded on the sandbox. TIAD's GraphQL.json is only a detector of changed queryIds.
- `tools/sweep_tweets.py` (broad strict sweep) and `tools/json_to_schema.py` (schema drafts; check its shared-type guesses, reduced
  users are not `User`) live in the workspace's `tools/`.

## Generated clients
- Regeneration: in the generated directory, move the `twitter-openapi` submodule to the spec commit, bump the version in
  `tools/openapi-generator-config.yaml`, remove what `tools/win/clean.ps1` lists (Python: `rm -rf test` too, or `.openapi-generator/FILES`
  loses the tests), run the generate command from `tools/win/gen.ps1`. TS: do **not** run `tools/win/replace.py` (it drops the `prepare`
  script and the ESM build fields, and npm then gets a package without `dist/`), but restore the committed `tsconfig.json`
  afterwards (its `declarationMap` / `sourceMap` are replace.py's and the generator drops them); after the jar run `npm install
  --package-lock-only` (it writes the lock and then fails in `prepare` while there is no `node_modules`; `npm ci` builds) and
  compare `package.json` with the previous release (`npm pack --dry-run` lists 5,400+ files). Wrapper: bump version and generated
  dependency, pin the spec hash (`client.py` / `src/api.ts`), add typed helpers with e2e tests for new operations. Conventional
  commits: `generated: regenerate X from twitter-openapi <sha>`, `wrapper: X on generated X`.
- The TS lockfile can only resolve the new generated version after npm has it (the packument lags ~10 min): a follow-up PR.
  twitter-snap then takes `^x.y.z` (its own packages are exempt from pnpm's minimumReleaseAge).
- Single e2e tests, with the cookie linked into the wrapper directory: Python `uv run python -m pytest test/api -k <name>`
  (`cookie.json`; the README's `uv run pytest test/api` dies at collection with `No module named 'test.api'` here), TS `npx vitest
  run test/api/<file> -t '^<name>$'` (`cookies.json`) after `npm ci` and `npm install --no-save
  ../twitter-openapi-typescript-generated`, which links the local generated package. The tests log timeline posts: keep their
  output out of anything shown.
- The TS wrapper's `cookie.json` is not gitignored (its `cookies.json` is); the Python wrapper's is. Biome checks the
  linked `cookies.json` too and reports it as one more error (`cookies.json format`): take the link out before comparing
  lint counts with master. The wrappers expose cursors and rate-limit headers and
  deliberately have no pagination helper.

## twitter_api_safe_relay
- Everything the relay serves lives under `/i/api` like the X web app; dispatch paths inside are relative to `https://x.com/i/api`.
  `x-profile-name` selects a profile. Anything else is a Hono 404; a form-encoded POST body or an endpoint X itself rejects comes back
  as a relay 500.
- The relay and the clients do not reference each other: the clients only document that the endpoint is configurable, the recipe
  for pointing one at the other is in the relay's README.
- Its tests and a throwaway relay for e2e take `X_COOKIE_FILE` through `twitter-api-safe-test-utils` (headless Chromium with the
  cookies added); `node file.ts` runs TypeScript directly on Node 24. Every CI run logs in to X three times (one per Node version).
- The catalog `packages/server/requests.ndjson` is recorded with `twitter-api-safe-dump` (`--cookies`, `--headless`), merged line by
  line, `recordedAt` stamped.
- Local run for reviews: `tools/relay_local/` (recipe in `tools/README.md`). Session cookies seeded without `expires` vanish when the
  seeding context closes; the relay then opens x.com logged out and every `/i/api/*` request hangs while `/health` answers. Dashboard
  entries exist only while a page is connected to `/api/events`.

## twitter-snap (+ -api)
- pnpm + biome + vitest; default branch `master`; tests hit X as guest and need ffmpeg. `node bin/dev.js` runs the stale `dist/`:
  `pnpm build` before verifying a change. `node bin/run.js <url> --sessionType guest --simpleLog -o <path>` renders public posts and
  pixiv without a cookie; a cookie session renders the whole conversation up to `--limit` (use `--limit 1` or `{id}` in the name).
  pixiv answers R-18 works (`xRestrict: 1`) without a session with every `urls` entry `null` and `/pages` `error: true`; twitter-snap
  then renders the card without pictures and reports no error. `cookie.json` (twitter-secrets `cookie_json`) also holds a pixiv
  login (`PHPSESSID`, `device_token`; replaced with a fresh export from the maintainer on 12-15, twitter-secrets #3, a first
  export of another session was answered 401 on every ajax call, cause unknown):
  `--session-type=file --cookiesFile=../cookie.json` renders R-18 works, as twitter-snap-api does with its `cookies.json`.
  CI can lose guest access on single runners (every render test fails with ENOENT on the output): rerun before suspecting the change.
- Pipeline: satori → SVG → `@resvg/resvg-js` (sharp was dropped: it refuses SVGs above 32767 px, which a many-photo post reaches at
  scale 2). satori ≥ 0.34 lays out like a browser: content-box by default and absolutely positioned elements painted above in-flow
  siblings; `renderPng` therefore wraps the element with `<style>* { box-sizing: border-box }</style>` and the poll texts are
  `position: relative`. A satori bump still needs a visual pass: `tools/og_compare/` (`render.sh <outdir> node bin/run.js`,
  `compare.cjs <a> <b>`, `montage.cjs`; they need `sharp` installed next to them). satori 0.33.5 to 0.64.0 pins `fflate` 0.7.3
  (medium advisory, not fixable in range); 0.64.1 pins 0.7.5, and `@shuding/opentype.js` (`^0.7.3`) follows only with
  `pnpm update fflate --depth 99 --no-save`.
- satori 0.64 (looked at on 2026-12-02 with 0.64.2, not adopted): the layout is computed at 1/64 px and box edges are drawn on
  whole pixels (option `pointScaleFactor`, default 1), but the SVG's own height stays unrounded, and resvg-js rounds the size and
  stretches the drawing to it. Horizontal edges are then blended over two rows, the more the further down, the video blank's
  included, which leaves a pink row under the video. A height with a fraction comes from an `<img>` with a width and no height,
  and from a px `line-height` on a parent whose children set another `font-size`: satori (0.63.2 too, which rounds the result)
  hands it down as a ratio of the parent's font size, Chrome as the length. Text lines are 3 to 4 % narrower than on 0.63.2
  (two lines measured) and as wide as Chrome sets the same font, so line breaks move. What shows it: the `height` of the
  `<svg>` satori returns is not a whole number (write the SVG out from the built `dist/utils/render.js`). The row is pale
  (`e2badf`, `f1d0f0` in an mp4 frame): the marker scan below misses it, `r-g > 30 and b-g > 30` finds it. 0.64.3 gives
  the same heights and the same output as 0.64.2 (seven posts, 2026-12-03).
- Text is a flex-wrap of UAX #14 units (`linebreak`, `src/utils/text.ts`); satori has no inline flow. satori clips an `<img>` only by its
  own `borderRadius` (put border + radius on the image). Fonts: `loadFonts(dir)` (Segoe UI / Meiryo set), twemoji images and Noto
  subsets from Google Fonts as satori asset fallback (`src/utils/render.ts`).
- Video: the image renderer paints the first video's frame in `#ff00fe`; `RenderBasicVideo` finds the box on the PNG (`pngjs`) and overlays
  with `overlay=…:format=rgb,format=yuv420p` (keep the RGB step) through an alpha mask for the corners; blanks need even inner sides,
  otherwise marker-colored rows remain (check renders with a full-frame scan for `r>150,g<120,b>150`). `ffmpegTimeout` goes to
  fluent-ffmpeg in seconds. The e2e `--noCleanup` test expects `temp-0-0.png` + `temp-1-0.mp4`.
- Library path: `getSnapAppRenderWithCache` never installs twitter-snap's own `fetchApi`, and the TS client captures `fetch` at import
  time: to feed a saved response, replace `TwitterOpenApi.fetchApi` (`tools/render_saved_tweet.mjs`). The CLI logger used to swallow
  render-stream errors (fixed in 0.4.2); a "success" without a file means run through the library to see the exception.
- Layout reference for X UI work: `tools/x_dom_styles.py` (Playwright + cookie) dumps computed styles and screenshots of the real article;
  match sizes and colors from that. Guest `TweetResultByRestId` carries polls and `birdwatch_pivot` but never `callToAction`.
- Decided with the maintainer: media is never folded into a carousel (photos stacked at full width in their own proportions, videos
  one after another); plain themes show nothing that depends on when the snap was taken (no views, a running poll as choices +
  end date), the X reference theme may; dates carry the year; phrase-level Japanese wrapping (BudouX) was declined; a translation
  replaces the text under the "Translated from <language>" line and `--translate <lang>` is never implied; no codec / container /
  quality tables in front of ffmpeg (`--ffmpegAdditonalOption` carries the rest).
- README: one `# comment` + command per feature, no per-feature images or sections. Its samples are the 🍊 post
  1770222178279252062, the poll 1604617643973124097, the photo 1349129669258448897 and the SpaceX quote 2112637394654822514,
  rendered with `TZ=Asia/Tokyo`; no Community Note sample.
- Renders for the maintainer: `screenshot/{date}/<theme>/<sample>.png` (`x-reference/`, `default/`, `x.com/` for the real page;
  `-before` / `-after`, `-dark`; an mp4 next to its `-frame.png`).
- twitter-snap-api: `width: 1440, scale: 2` (a 720 px layout at 2×), one render at a time (`createMutex(1)`, so one stuck render queues
  everything), `Failed to get snapshot` for any empty result; GPU images (`Dockerfile.nvenc` / `.qsv` / `.full`) run Node 22 from nodesource,
  `Dockerfile` is node:26; all four images copy the BtbN build of `build.sh` (n9.1 release line) into `/opt/ffmpeg`. `test/app.test.ts`
  needs a `cookie.json` in the repo root (without it every X test answers 500).

## Other repos
- TwitterInternalAPIDocument: the generator (cron 21:00 UTC, started between 09:00 and 12:30 JST, with the sandbox cookie) commits
  the documents to `develop` and keeps one bot PR "Update Document" open against `master`. Merging it is delegated
  (`tools/tiad_check.py` first, merge commit, `develop` stays); the merge call once answered 502 after the merge had gone
  through, so read the PR back before retrying. New X features show up in `docs/json/i18n/<lang>.json` (the web client's strings
  by hash; a new string is English in every language until it is translated), in `GraphQL.json` and in the feature switches of
  `InitialState.json`. `docs/deck/` is the same set read from pro.x.com (X Pro), a build of its own: it lacked what
  `docs/json` had on 2026-11-17 .. 11-19 and carried a switch and query ids that `docs/json` did not have on 11-20.
  The generator reads only the scripts of `ScriptLoadJson.json`, a list keyed by chunk name (X cuts names at 109 characters;
  no two ids share a name). The page's inline runtime has two maps, id → name and id → hash, and names a chunk file
  `(names[id] || id) + "." + hashes[id] + "a.js"`; an id can be written `8e4`. Until #1155 (merged 2026-11-29) the generator listed the ids of
  the name map only: of 982 chunks of build deb8735, 324 have no name (X Pro 51b6321: 320 of 988), and an operation X
  moves into one leaves the documents while the client keeps it (46 between b0a6ff7 and 9d554e5, 35 of them community
  ones); `tools/tiad_chunks.py` tells such a loss from a removal by X. One of those chunks bundles the PayPal SDK, whose
  `e.exports=` bodies are no webpack modules. Logged out, x.com serves another client (`x-web`), without that chunk map.
  A change of the generator is checked without Actions: store the logged-in page once (`TwitterHome` / `TwitterDeck` of
  `lib/twitter.py` with the x.com cookies only, `get_home()`, `response.text`), then run `generator.py` with `get_home`
  replaced by a read of that file, `ENV=Develop`, `COOKIE_FILE` pointing nowhere and `OUTPUT_DIR` at a copy of develop's
  `docs` (X Pro: `CLIENT_TYPE=Deck`, `docs/deck`); the scripts come from the public CDN, and the unchanged code
  reproduces develop's documents except `MetaData.json` (54 s for the web client).
  Avoid changes to its code unless asked; Dependabot is delegated there too. No PR checks, and code runs
  from `master`: the local check is `uv sync --frozen` on the merged lock, `lib.md.gen_md_graphql` over `docs/json/GraphQL.json`
  compared with the committed `docs/markdown/GraphQL.md` (pandas only feeds `to_markdown`), and `ruff check` against master's findings.
- x-client-transaction-id-pair-dict: `pnpm start` yields 30 pairs in a few minutes without a proxy (`PAIR_MAX=2` for a quick check);
  pairs stay valid for weeks; not on npm. Its workflow (every four hours) opens x.com logged out through one proxy of
  `PROXY_LIST`, picked at random for the whole run: when that one does not answer, all 30 navigations time out and nothing
  is committed (`gh run rerun <id> --failed`; no account is involved). Lqm1/x-client-transaction-id 0.3.2 was verified identical to the frontend (2026-10-19).
- private_bot: LINE bot calling twitter-snap-api over HTTP; depends on the TS clients directly.
- In the workspace since 2026-12-02, maintained since 12-03: latest-user-agent, whose `header.json` the spec's harness,
  TwitterInternalAPIDocument, twitter-snap's pixiv service and the workspace's tools fetch from raw.githubusercontent.com
  at run time; twitter-openapi-docs (left as it is: the committed 2023 build on Pages loads the spec from
  twitter-openapi's `main` at run time; `Builder` stays switched off); twitter-tid-deobf-fork;
  x-client-transaction-id-generater (npm; a dependency of the TS wrapper) and x-client-transaction-id-extract-browser
  (npm; puppeteer plus the generater; pair-dict depends on it). None has a PR check or a `dependabot.yml`; the three
  with a live workflow run it on a schedule and on every push to `main`. pixiv-latest-version was removed from the
  workspace on 12-03 and is no longer maintained (pixiv's web client dropped the `version` it tracked).

## LINE WORKS (private_bot, return-line-notify, line-works-sdk; recorded 2026-12-23)
- private_bot posts to LINE through return-line-notify, i.e. from a LINE WORKS account. The maintainer named one room for tests; its login
  is not stored here. Check the member count of a room before writing into it: room names repeat.
- Uploads: the web client sends `encodeURIComponent(name)` in the path request, `X-extras` and the multipart part. Success is
  `message: "success"` in the body, not the HTTP status; its code handles `3020`, `3100` and `429` / `4101` as refusals.
- `sendMessage` answers with `messageNo`. Replies (type 37, `extras.referenceMessageInfo.messageNo`) are switched off for LINE rooms in the web
  client; the server accepts them, but the LINE mobile app shows plain messages (seven tries in a LINE group: old and recent, own and foreign quoted
  message, full reference, JSON body, type 1, sticker 38; seen by the maintainer). By its code the web client allows replies in 1:1 LINE talks: untried.
- The login cookie `NEO_SES` is issued for 24 hours. line-works-sdk up to v3.10 loses it from its upload session then: images get 401, text goes on,
  a restart helps (it loads `cookie.json`, which has no expiry). Reproduced by expiring the cookie; fixed in line-works-sdk #1.
- When someone replies in the LINE app, the message in LINE WORKS is type 37 and its `referenceMessageInfo` holds the quoted text, also for
  messages sent from LINE WORKS.
- The official bot's webhook did not deliver a message of the LINE WORKS account (one try with `/receive`; the next event was a member's
  message). Reason unknown. So the LINE id of those messages is not available; a reply to one is resolved through LINE WORKS instead:
  `sendMessage` returns the `messageNo`, and the reply in the history names it in `referenceMessageInfo` (seen for text, image and Flex).
- A LINE message id seems to hold its send time (undocumented): `(id >> 24) * 10 + 1412831304009` is the event `timestamp` in ms. Three
  samples: a live event (the constant is taken from it), another live one (0.20 s off), the example in LINE's docs of 2023-08 (0.07 s off).
  For one card sent through LINE WORKS the time in the LINE id was 0.10 s after the `createTime` of LINE WORKS.
- Messages of the official bot do not show up in the LINE WORKS history either (one try).
- Flex Messages (`send_flex_message` of line-works-sdk) sent from LINE WORKS into a LINE group are displayed in the LINE app. Observed there:
  `spacing` and `paddingAll` on nested boxes had no effect (cause unknown), `width`, `height`, `cornerRadius`, `backgroundColor` and the
  body's `paddingAll` work, so gaps are empty boxes. Text size `xs` is about as large as normal LINE text. A WebP image was displayed.
  LINE WORKS stores a uri `action` on the body box, and answers `200` also to a card with an invalid image URL.
  Correction (12-23, the maintainer's screenshots of the LINE app in dark mode): on the body itself `backgroundColor`, `styles.body` and
  `paddingAll: 0px` had no effect, the bubble stays white with its own padding; `backgroundColor` of nested boxes works. An HTML
  approximation does not show this: a card is sent to the test room and looked at before the merge.
  What works: an absolute box behind the content, not as the first child. Absolute offsets count from the edge of the card, not from inside the
  padding; a relative offset moves a box without changing the card's height, so content can be laid over the body's padding (both seen in
  screenshots). A 1px white line stays on the round corners.
- `sendMessage` answering `200 OK` does not mean delivered: the message's `messageStatusType` in `getChannelInfo` was `FAILED` for a card with a
  box as `hero`, `NORMAL` for the others (reason of the failure unknown). Also `FAILED`: a bubble with only a `header`, only a `footer`, and a
  carousel of one bubble. None of the failed ones has a `body` at the top level. LINE's docs (read in full 12-23) use the body's `backgroundColor`
  and `styles` normally, so what is ignored here is not explained by them; 13px is the default body padding of a `kilo` bubble.
- The MQTT notification of a text reply is `nType` 27, of a sticker reply the usual 18; both name only the quoted `messageNo`, the text comes from
  the history (`getChannelInfo`). There a quoted image has an empty `content`. Seven messages sent from the app gave seven notifications.
