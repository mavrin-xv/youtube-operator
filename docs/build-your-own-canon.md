# Build your own canon: youtube-operator

The gates, the review windows and the scripts are the mechanism. The opinions inside them are a shipped example from a general how-to channel in English: the title rules and title shapes, the bait and opener word lists, the eight script structures, the 100-point topic matrix. Keep the mechanism. Replace the lists and weights with ones drawn from your own top videos, and write every lesson from a review into one file you own: the channel canon.

## What is baked in

| File | What it holds | Slot that overrides it |
|---|---|---|
| `skills/packaging-lab/references/title-rules.md` | Working rules, six title shapes | `templates/channel-canon.md` (your copy), section Titles |
| `skills/packaging-lab/scripts/title_score.py` `BAIT`, `VAGUE`, `STOP`, `CFG` | Bait and vague words, length band, keyword position, penalties | `titles.*` in the config JSON |
| `skills/packaging-lab/references/thumbnail-checklist.md` | Thumbnail text and layout rules | `templates/channel-canon.md`, section Thumbnails |
| `skills/retention-script/references/structures.md` and `first-30-seconds.md` | Eight structures, a 6-minute layout, opening rules | `templates/channel-canon.md`, sections Openings and Structures |
| `skills/retention-script/scripts/script_lint.py` `OPENERS`, `WEAK_PHRASES`, `OUTRO`, `PROMISE`, `DEFAULTS` | Phrase lists, speaking rate, sentence and reset limits | `script.*` in the config JSON |
| `skills/topic-finder/references/priority-matrix.md` and `topic_score.py` `MAX`, `GATE` | Seven criteria, their points, the proof gate | `topics.*` in the config JSON |

The config JSON is one file for the three scripts. Copy `templates/youtube-operator.example.json` to `work/channel.json`, edit the copy and pass it with `--config work/channel.json`. A flag on the command line beats the config, the config beats the built-in default, and a run without `--config` behaves as before. Each script reads only its own section and ignores keys it does not know. A list key replaces the whole built-in list, so keep the shipped entries you still want. An empty `script.weak_transitions` or `script.promise_words` switches that check off. `topics.max` replaces all seven criteria at once: if you drop `contribution` or `evidence`, set `topics.gate_criteria` too, or the script stops with a config error.

Not in the config, edit the script if you need a different value:

- `title_score.py`, function `score()`: the point split (15, 15, 10, 20, 10, 10, 10, 10) and the partial scores.
- `outlier_finder.py`: `TIERS` (10x breakout, 5x strong, 2x good) and the title shape patterns in `shape()`. The listing floor is a flag, `--min-ratio`.
- `video_review.py`, function `shape()`: the retention curve lines (under 50% at 0:30 is a cliff, a 25-point slide, the 1.5 ratio). The CTR read uses your baseline file (`examples/data/baseline.json`) and `--min-impressions`.
- `comment_questions.py`: `QWORDS`, `PRAISE`, `SPAM` and `STOP` are English word lists. Rewrite them for another language. Grouping takes `--overlap` and `--min-group`.
- `publish_lint.py`: `PLACEHOLDER` (TODO, TBD, lorem ipsum), the warning above 3 hashtags and the chapters warning for videos over 5 minutes.

YouTube's own limits (100 characters, 5,000 bytes, 1280x720, chapter rules) are facts, not taste.

## Recipe 1. Packaging rules: from your top 20% videos

Inputs: your last 30 to 50 uploads older than 14 days. The top 20% by views are the good samples, the bottom 20% the bad ones. Set aside 2 from each group before you start.

1. Get the bar: `python3 skills/channel-lane/scripts/channel_audit.py mine.json --last 50`. It prints the median, the top 20% line, the outliers and the misses. Build `mine.json` as the channel-lane skill describes.
2. Write the titles of the top group into `work/top.txt` and of the bottom group into `work/bottom.txt`, one per line.
3. Lint both with the shipped rules: `python3 skills/packaging-lab/scripts/title_score.py --file work/top.txt`, then the same for `work/bottom.txt`. Note every check that punishes a top title or lets a bottom title pass at 90 or more. Those rules are wrong for your channel.
4. Measure the top group: length range, word count, where the deciding word sits, which words repeat. Do the same for the thumbnails by eye: words of text, number of elements, face or object.
5. Strip the topic from each top title and keep the shape. Compare with the shape table that `outlier_finder.py --sample neighbours.json` prints for your neighbours. Keep a shape that appears 3 or more times in your top group.
6. Copy `templates/channel-canon.md` to `work/channel-canon.md`. Fill Titles and Thumbnails: one line per rule, with the videos it came from and their ratio to your median.
7. Put the measurable part into `work/channel.json`: `titles.best_length`, `titles.word_count`, `titles.front_chars`, and words that only appear in the bottom group into `titles.bait`. Remove a shipped bait word if your top group uses it and holds viewers.

Test: lint the 4 held-out titles with `--config work/channel.json`. The two top titles should outscore the two bottom ones. If they tie, the config does no work yet: go back to step 3.

## Recipe 2. Openings and structures: from retention

Inputs: scripts or transcripts of 5 top videos and 3 weak ones, with the retention export for each. One top video held out.

1. For each video run `python3 skills/analytics-loop/scripts/video_review.py --traffic t.csv --retention r.csv --length M:SS` and copy the 0:30 number and the top drops.
2. Mark each script for the linter (`## Block` headings, `[payoff]`) and run `python3 skills/retention-script/scripts/script_lint.py script.md --wpm <your rate>`. Measure the rate once: words in a real take divided by its minutes.
3. Line the drops up with the script. Collect the phrases that sit at the drops (your own throat-clearing and filler) and the ones that open the videos with the best 0:30 number.
4. Name the structure of each top video in your own words and note where the payoff landed as a share of the length.
5. Fill Openings and Structures in `work/channel-canon.md`. Put your filler phrases into `script.openers`, `script.weak_transitions` and `script.outro`, your rate into `script.wpm`, and the longest stretch without a visual change that held viewers into `script.reset`.

Test: lint the held-out top script and one weak script with `--config`. The weak one should collect more warnings, and the warnings should point near its real drops.

## Recipe 3. Topic weights: from videos you already published

Inputs: 10 to 15 published videos with their 28-day views against your median. 3 held out.

1. Score each one as you would have before making it: `python3 skills/topic-finder/scripts/topic_score.py --template > work/past.csv`, one row per video.
2. Run `python3 skills/topic-finder/scripts/topic_score.py work/past.csv` and put the real ratio next to each total.
3. Find the criterion that separates your hits from your misses and the one that does not. Move points between them in `topics.max`. Add a criterion your channel depends on as a new key (it becomes a CSV column). Change `topics.gate_criteria` only if a video with 0 in that column did well more than once.

Test: score the 3 held-out videos with `--config`. The order should match the order of their real ratios.

## Recipe 4. Lessons from each review

Inputs: every 28-day postmortem (`skills/analytics-loop/templates/postmortem.md`) and the decision journal.

1. When a postmortem is done, copy its two lesson lines into the Lessons log of `work/channel-canon.md` with the date, the video and the number behind the lesson.
2. A lesson seen on one video stays in the log as "unverified". When a second video shows the same thing, move it up into the rule sections, or into `work/channel.json` when a script can check it.
3. Update `baseline.json` (CTR per source, AVD percent, R30) from the last 10 to 20 videos at the same time.

Test: before each new video, check its package and script against the canon. A canon that passes everything, including your last miss, needs sharper rules.

## When to recalibrate

- After every 28-day postmortem: one line in the Lessons log.
- After about ten new videos: rerun recipes 1 and 3 on the fresh top 20%.
- When the main traffic source changes (search to browse, or the reverse): rerun recipe 1, the title rules differ by surface.
- When the voice, the format or the average length changes: remeasure `script.wpm` and rerun recipe 2.

Date `work/channel-canon.md` and `work/channel.json` and name the videos and the window they came from.

Shared method for all packs: https://github.com/mavrin-xv/agent-skill-packs/blob/main/docs/build-your-own-canon.md
