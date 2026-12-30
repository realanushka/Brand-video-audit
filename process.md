# Build diary: what we did, what went wrong, how we solve it

This file is updated after every phase. Times and numbers were measured on this PC.

> **Charts, and the location of every output:** see [chart.md](chart.md).

The plan is in `architecture_structure.md`. Test details are in `brand-video-audit\tests\models\results.md`.

## Where we are

| Phase | Status |
|---|---|
| 0. Agree the plan | Research and both guides are written. Going ahead without waiting for MarkGrid's written yes (your decision) |
| 1. Set up the PC | **Done**, 23 December 2026 |
| 2. Try each model alone | **Done**, 23 December 2026. Backup plans chosen for 4 tests |
| 3. Brands and rules | **Done**, 23 December 2026. The brands still have to answer our questions |
| 4. First full run | **Done**, 23 December 2026. Checked by the user on 24 December |
| 5. Full rule checks | **Built and tested**, 24 December 2026. The user ran it too, with the same findings. Left: Label Studio and a real creator ad |
| 6. Tips and full report | **Built and tested**, 24 December 2026. The user ran it too, with the same result. Left: real brand photos, a person to approve the sentences, UVQ (optional) |
| 7. API and database | **Built and tested**, 24 December 2026. Since Phase 8 it is used through the website |
| 8. Website | **Built and tested**, 24 December 2026. The user ran a real video on it too. Left: a new person must try it without help |
| 9. Second draft | **Built and tested**, 24 December 2026, with invented ads and a shortened Tanishq2. Left: a real ad before and after a creator's changes |
| **Improvement areas** (added to phases 6 and 8) | **Step 1 built and tested**, 24 December 2026; story and audience fit on 25 December. See [the section](#improvement-areas-an-addition-to-phases-6-and-8). Left: "Useful" buttons |
| **Plain questions** (added to phase 8) | **Built and tested**, 25 December 2026. See [the section](#plain-questions-on-the-result-page-an-addition-to-phase-8). Left: a new person must try it |
| **Shorter music part** (added to phase 8) | **Built and tested**, 25 December 2026. See [the section](#shorter-music-part-on-check-a-video-an-addition-to-phase-8) |
| **Only relevant questions** (added to phases 5, 8 and 9) | **Built and tested**, 25 December 2026. See [the section](#only-relevant-questions-and-the-go-live-answer-first-an-addition-to-phases-5-8-and-9). Full new audits of both Tanishq videos worked |
| **Storytelling and audience fit** (improvement areas, step 2) | **Built and tested with Qwen**, 25 December 2026. Since 29 December Gemini does this, and Qwen is the backup |
| **Gemini as the main viewer** (added to phases 4 to 9) | **Built**, 29 December 2026, 4 real runs on 2 videos. See [the section](#gemini-as-the-main-viewer-29-december-2026). Left: 10 to 15 videos with known answers |
| 10 to 12 | Not started |

---

## All commands in one place

Use PowerShell. **Always run the first line first**; the other commands only work from this folder.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
```

**The easy way: the website.** Close other programs first. This opens two windows and the browser. Close both windows to stop.

```powershell
.\start.cmd
```

**Or run one video without the website.** Close the website windows first. Close other programs first, and run only one audit at a time.

```powershell
# Tanishq1.mp4 (21 s): about 6 minutes
.venv\Scripts\python -m audit.run --video ..\samples\Tanishq1.mp4 --brand tanishq

# Tanishq2.mp4 (44 s): about 12 to 14 minutes
.venv\Scripts\python -m audit.run --video ..\samples\Tanishq2.mp4 --brand tanishq

# Invented ad, with a brief and a form: about 7 minutes
.venv\Scripts\python -m audit.run --video tests\media\invented_ad.mp4 --brand atog --brief atog_halo_valentine --form form.example.json

# Your own video: change the path and the brand (atog, moi_soi or tanishq). MP4 or MOV, up to 2 minutes and 200 MB
.venv\Scripts\python -m audit.run --video "D:\path\to\video.mp4" --brand tanishq
```

**Open the newest report, after the run is finished**

```powershell
Invoke-Item (Get-ChildItem runs -Directory | Sort-Object Name | Select-Object -Last 1 | Join-Path -ChildPath report.html)
```

**Is it still running?** Use a second PowerShell window, and run the `Set-Location` line there too.

```powershell
# The steps that are finished in the newest run, with their times. "report.json" is the last one
Get-ChildItem (Get-ChildItem runs -Directory | Sort-Object Name | Select-Object -Last 1).FullName -Filter *.json | Sort-Object LastWriteTime | Select-Object LastWriteTime, Name

# Is an audit program open? No answer means that nothing is running
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object CommandLine -like '*audit.*' | Select-Object ProcessId, CommandLine

# Is an AI model loaded now?
ollama ps
```

To stop an audit, press `Ctrl+C` in its own window.

**Check that the whole code works** (about 1 to 2 minutes; it should say "259 passed")

```powershell
.venv\Scripts\python -m pytest tests\unit -q
```

Each phase below has its own commands. Phases 10 to 12 get theirs when they are built.

---

## Real videos we have run

Folders are in `brand-video-audit\runs`. Open `report.html` inside one to see the result. All runs first said "Needs a person", with 0 must fix. None had a brief.

| # | Video | Run by | Phase | Folder | Time | Checks waiting | Found, please confirm |
|---|---|---|---|---|---|---|---|
| 1 | `Tanishq2.mp4` (44 s, event talk) | Claude | 4 | `20261223-230141-tanishq` | 8.8 min | 8 of 8 | Nothing |
| 2 | `Tanishq1.mp4` (21 s, song) | Claude | 4 | `20261223-231317-tanishq` | about 6 min | 8 of 8 | Nothing; possible words in the song |
| 3 | `Tanishq2.mp4` | **User** | 4 | `20261224-093452-tanishq` | 8.9 min | 10 of 10 | Nothing |
| 4 | `Tanishq2.mp4` | Claude | 5 | `20261224-101837-tanishq` | 10.3 min | 12 of 12 | Chanel (0:36), "In association with" (0:04) |
| 5 | `Tanishq2.mp4` | **User** | 5 | `20261224-104020-tanishq` | 12.4 min | 12 of 12 | The same two as run 4 |
| 6 | `Tanishq2.mp4` | Claude | 6 | `20261224-113652-tanishq` | about 13.6 min, in two parts (problem 54) | 13 of 13 | The same two as run 5, and the music |
| 7 | `Tanishq2.mp4` | **User** | 6 | `20261224-122118-tanishq` | 11.7 min | 13 of 13 | The same three as run 6 |
| 8 | `Tanishq1.mp4` (21 s, song) | **User** | 6 | `20261224-124435-tanishq` | about 6 min | 13 of 13 | Music, and "De Beers Group" (0:17) |
| 9 | `Tanishq2.mp4` | **User**, on the website | 8 | `20261224-144459-tanishq-8cad` | about 17 min | 12 of 12 | The same three as run 7. The user then answered 3 checks |
| 10 | `Tanishq2.mp4` | On the website | 8, with improvement areas | `20261224-170236-tanishq-01b9` | about 16 min | 12 of 12 | The same three as run 7 |
| 11 | `Tanishq1.mp4` | On the website | 8, with plain questions | `20261225-144028-tanishq-1696` | about 10 min | 11 of 11 | Music, and "De Beers Group" (0:17). All 11 were then answered "no problem" |
| 12 | `Tanishq2.mp4` | **User**, on the website | 8, newest version | `20261225-183052-tanishq-3e1d` | about 18 min | **3** of 12 | Music, "In association with" (0:04), Chanel (0:36). All 3 were then answered "no problem", so it says "Ready for your sign-off" |

- **Run 12 is the first full Tanishq2 run with fewer questions and the story areas.** Storytelling: 3 of 5 points found, 2 not sure. Audience fit: 2 of 3 found, 1 not sure.
- **The folders of runs 9, 10 and 11 are gone.** Their videos were deleted on the website on 25 December, and that also deletes the audit folders. The report text, answers and decisions are still in the database.

The invented ad is not in this list, because it is not a real video.

---

## What the tool checks (parameters)

From `updated_ai_influencer_video_audit_questions.md`. Status on 26 December 2026. Update it after every phase.

✅ = works now · 🟡 = partly · ⏳ = later phase · 👤 = a person judges

### 1. Compliance: hard rules (Q2, Q4)

| Parameter | Status |
|---|---|
| "Ad" label is there and shown long enough | ✅ then 👤 |
| Risky claims (health, money, "number one") | ✅ then 👤 |
| Banned words | ✅ |
| Platform's paid-partnership setting | 👤 |
| India rules | 🟡 no lawyer has approved them |
| US and UK rules | Not planned; our three brands sell mainly in India |

### 2. Brand and campaign match (Q2, Q6)

| Parameter | Status |
|---|---|
| Required messages, promo code, offer, call to action | ✅ if there is a brief |
| Hashtags and caption | ✅ if you give the caption |
| Competitors and other brands | ✅ then 👤 |
| Logo and brand look | 🟡 reads logo text; compares logo pictures if the brand gives them |
| Brand tone | 👤 |

### 3. Product accuracy (Q2)

| Parameter | Status |
|---|---|
| Correct product name and approved claims | 🟡 |
| Correct product is shown | 🟡 finds the closest moments if the brand gives photos, then 👤 |

### 4. Content quality (Q1, Q11)

| Parameter | Status |
|---|---|
| Hook: does it start fast? | ✅ as an idea, never a stop |
| Hook: is it interesting? | 🟡 AI says if the start makes people curious (part of Storytelling), then 👤 |
| Brand or product name: there, and early enough | ✅ as an idea |
| Picture: blurry, very dark, or a small video size | ✅ as an idea; the limits are first guesses |
| Subtitles missing | ✅ as an idea |
| Ending: people are told what to do | ✅ as an idea, English only |
| Product shown clearly and long enough | ⏳ needs real brand photos |
| Pacing: silences, long unchanged shots | ✅ as an idea |
| Sound: too quiet, noise behind the voice | 🟡 noise is checked only when no music plays |
| Text shown too briefly | ✅ as an idea |

### 5. Creative quality (Q2, Q5)

| Parameter | Status |
|---|---|
| Storytelling and audience fit | 🟡 AI ideas with proof, "3 of 5 points found". See [the section](#storytelling-and-audience-fit-with-a-gemini-switch-improvement-areas-step-2) |
| Creativity, authenticity | 👤 AI can't judge these reliably, and they can't promise views |

### 6. Proof for each problem (Q13)

| Parameter | Status |
|---|---|
| Time, picture, exact words, rule and reason | ✅ |

### 7. Result (Q15, Q17 to Q21)

| Parameter | Status |
|---|---|
| Decision, or "Needs a person" | ✅ |
| Ordered fixes: caption, edit, voice-over, reshoot | ✅ |
| Message for the creator, "what is good", subtitle file | ✅ a person reads them first |
| Music rights: flag them, never approve them | ✅ then 👤 |
| Second draft: fixed, still open, new, cannot check | ✅ "Fixed" often needs a person's answer first |

**Different from the questions file:** it asks for scores and confidence levels. We show a status with counts ("2 to fix, 5 waiting"), and "clear", "check this" or "could not tell", because a score can hide one serious problem.

**Still needed:** never-say lists from Tanishq and Moi Soi, a real campaign brief, real creator ads for testing, and someone to approve the legal rules.

---

## Phase 1. Set up the PC

### What was run

| Step | What | Main command |
|---|---|---|
| 1.1 | Settings so that downloads go to D: | `[Environment]::SetEnvironmentVariable("HF_HOME", "D:\hf-cache", "User")` and four more |
| 1.2 | Project folder, `.gitignore`, `settings.toml` | Made `D:\Video-Influencer-Audit\brand-video-audit` |
| 1.3 | Exact package versions | `uv pip compile` made `requirements.lock` |
| 1.4 | 119 Python packages in `.venv` | `uv pip sync requirements.lock` |
| 1.5 | Ollama 0.40.25 in `D:\Ollama` | `OllamaSetup.exe`, after checking its signature and checksum |
| 1.5 | Two Qwen models | `ollama pull qwen3-vl:2b-instruct` and `ollama pull qwen3:4b-instruct` |
| 1.6 | Check that everything opens | Two Python checks and one question to each model |
| 1.7 | Starter code and tests | `.venv\Scripts\python -m pytest tests\unit -q`: 43 passed |

### Problems

| # | Problem | Cause | Solution | Status |
|---|---|---|---|---|
| 1 | Package install stopped at `hf-xet` | A file error while unpacking | Ran again with a longer time limit and fewer downloads at once | Solved |
| 2 | Speech and screen text crash if opened in one program (`WinError 127`) | Probably a clash: both bring a file named `libiomp5md.dll` | Each stage runs as its own program | Solved by design |
| 3 | The 4B model took 231 s to load the first time, then about 55 s | D: is a hard disk | Moved the models to `C:\ollama-models` (SSD): 19 to 34 s | Solved |
| 4 | The Ollama app does not start its server | Not known. It began after the models were moved | Start it directly: `Start-Process 'D:\Ollama\ollama.exe' -ArgumentList 'serve' -WindowStyle Hidden` | **Open.** Check after a PC restart |
| 5 | Little free memory (0.1 GB at the lowest) | The PC has 7.5 GB | One model at a time, unload after each stage, close other apps | Working, keep watching |

### Commands to check Phase 1

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.venv\Scripts\python --version
ffmpeg -version | Select-Object -First 1
ollama --version
ollama list
.venv\Scripts\python -m pytest tests\unit\test_core.py -q
```

**Good result:** Python 3.12, a version for ffmpeg and Ollama, two Qwen models in the list, and "43 passed". If `ollama list` does not answer, see problem 4.

---

## Phase 2. Try each model alone

### What was run

Run these from `D:\Video-Influencer-Audit\brand-video-audit`.

| Test | Command |
|---|---|
| Speech and language | `.venv\Scripts\python tests\models\try_speech.py ..\samples\Tanishq2.mp4 Tanishq` |
| Words in a song | `.venv\Scripts\python tests\models\try_song.py ../samples/Tanishq1.mp4` |
| Screen text | `.venv\Scripts\python tests\models\try_text.py tests\media\frames\t08.png` |
| Pictures | `.venv\Scripts\python tests\models\try_scene.py tests\media\frames\t13.png` |
| Meaning, old question | `.venv\Scripts\python tests\models\try_meaning.py` |
| Meaning, new question | `.venv\Scripts\python tests\models\try_meaning_wording.py` |
| Language check | `.venv\Scripts\python tests\models\try_language.py ..\samples\hindi_1.wav ..\samples\telugu_1.wav ..\samples\Tanishq2.mp4` |
| Spoken codes | `.venv\Scripts\python tests\models\try_code_hint.py` |
| Stop Qwen midway | `.venv\Scripts\python tests\models\try_stop.py` |
| Restart a job | `.venv\Scripts\python tests\models\try_restart.py` |

Clips: `Tanishq2.mp4` (44 s, English talk), `Tanishq1.mp4` (21 s, song), Hindi, Telugu and music clips with open licences (see `samples\SOURCES.md`), and one ad, one music clip and one text image that we made.

### Problems

"Tested" means the solution worked in a small test. It still has to be built into the project in the phase shown.

| # | Problem | Solution | Status |
|---|---|---|---|
| 6 | Speech wrote "Tanishk" for "Tanishq" | Give the model the brand and product names first | Tested. Build in Phase 4 |
| 7 | Speech wrote "foam" for "home" | Compare speech with the captions. If they differ, a person checks | Planned, Phase 4 |
| 8 | In a doubtful sound, the model invented "Tanishq" (or "You" without the name) | Ignore a line when its no-speech score is 0.6 or more | Tested on 2 videos. Build in Phase 4 |
| 9 | Words in a song were lost, because the voice filter removed them | Listen a second time without the filter. New words become "Please listen", never proof | Tested on 4 clips. Build in Phase 4 |
| 10 | Two captions over shiny gold were misread | Read several frames and join the answers | Planned, Phase 4 |
| 11 | The logo was read as "TANISHO", with a high score | Do not trust the score alone. Join readings and compare with the brand name | Planned, Phase 4 |
| 12 | A code with O/0 and I/l was misread | A person checks such codes | Planned, Phase 5 |
| 13 | Qwen mixed up "cures" and "does not cure": 3 of 10 right | Ask about the plain claim, not the "never say" rule: 10 of 10, then 10 of 12 on new lines | Tested. Done in Phase 3 |
| 14 | Qwen still missed 2 real claims | A person confirms every claim | In the design |
| 15 | The picture model missed a ring and was wrong about non-Latin writing | Never use those two answers alone. Check key moments again | Planned, Phases 4 and 5 |
| 16 | Spoken code LOVE51 was written "LOV51" | Give the right code as a hint, remove dashes, then compare. If it does not match, a person checks | Tested with a computer voice. Build in Phase 5 |
| 17 | Wikimedia Commons refused downloads ("too many requests") | Stopped asking, and used FLEURS and the Internet Archive | Solved |
| 18 | No open real creator ad was found | Made an invented ad. Test a real one in Phase 4 | **Open** |

**Correction:** I first called `Tanishq1.mp4` a clip with one invented word. It really has a song with words. That is how we found problem 9.

### Left for later

| Task | When |
|---|---|
| Check that Ollama starts after a PC restart (problem 4) | Your next restart |
| A real creator ad with a promo code and an "Ad" label | Phase 4 |
| Hinglish | Phase 10 |

### Commands to check Phase 2

Each line tests one model alone. Run one line at a time, and not during an audit.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
$env:PYTHONUTF8 = "1"
.venv\Scripts\python tests\models\try_speech.py ..\samples\Tanishq2.mp4 Tanishq
.venv\Scripts\python tests\models\try_language.py ..\samples\hindi_1.wav ..\samples\telugu_1.wav
.venv\Scripts\python tests\models\try_text.py runs\20261224-113652-tanishq\frames\0049.jpg
.venv\Scripts\python tests\models\try_scene.py runs\20261224-113652-tanishq\frames\0049.jpg
```

**Good result:** the spoken words; "hi" and "te" as languages; the text in the picture; and one sentence about the picture. The last line needs Ollama.

---

## Phase 3. Brands and rules

### What was built

| Step | What | File in `brand-video-audit` |
|---|---|---|
| 3.1 | Facts for ATOG, Moi Soi and Tanishq, written from the task PDF. Each has a source, and says who gave it: the client, a person or automatic | `brands\*.json` |
| 3.2 | Brand rules: ATOG 13, Moi Soi 3, Tanishq 3. Law and platform rules: 7 | `brands\*.json`, `rules\*.json` |
| 3.3 | Questions for the brands: 7, 8 and 9 | Inside each brand file |
| 3.4 | Picking the right rules for a video | `audit\brands.py`, `audit\context.py` |
| 3.5 | Sample brief: 15 rules and 4 questions | `brands\briefs\atog_halo_valentine.json` |
| 3.6 | Reader for PDF, Word, PowerPoint and Excel. A person approves every line | `audit\brand_import.py` |

### How to check it

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
$env:PYTHONUTF8 = "1"
.venv\Scripts\python -m audit.brands atog
.venv\Scripts\python -m audit.brands atog_halo_valentine
.venv\Scripts\python -m audit.brands moi_soi
.venv\Scripts\python -m audit.brands tanishq
.venv\Scripts\python -m pytest tests\unit\test_brands.py -q
```

**Good result:** the facts, rules and questions of each brand, and "13 passed".

**Checked:** 56 tests passed when Phase 3 was built. A script compared every text value in the brand files with the PDF, and all were found. It cannot see if something was left out, so please read the files once beside the PDF.

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 19 | The old files in `data\brands` had mistakes: ATOG without Telugu or its website, and label words marked "client confirmed" with no source | Wrote new files from the PDF. The old files were not changed | Solved |
| 20 | Moi Soi and Tanishq have no never-say list | The tool shows "Not provided. Ask the brand." It never means "all allowed" | Waiting for the brands |
| 21 | "Quiet" and "100% body-safe" are in the brief, but not in the product facts | They need proof from the brand; a person decides | Waiting for ATOG |
| 22 | Rules could not say "only for ads" or "only for paid deals" | Added two settings: `boosted_only` and `needs_deal` | Solved |
| 23 | Qwen mixed up the claim question (problem 13) | Every claim rule now has a plain claim, and `audit\judge.py` uses the new question. 7 of 8 new lines right; the other was "unclear" and goes to a person | Solved, earlier than planned |
| 24 | The document reader missed "Don’t" with a curly mark, Telugu bans, and lists under a "Never say:" heading | Fixed. All 11 ATOG bans in the PDF are now marked | Solved |
| 25 | Instagram and TikTok label rules could not be read on their sites | Saved as "unconfirmed"; a person checks the live page | **Open** |
| 26 | The law rules have no lawyer's approval | They always go to a person | **Open** |

---

## Phase 4. First full run

One command now turns a video into a report.

### What was built

| Step | What | File in `brand-video-audit\audit` |
|---|---|---|
| 4.2 | Check the video; take out sound, cuts, silences and frames with real times; catch short flashes of text | `prepare.py` |
| 4.3 | Language check, speech with times, filter for invented words, second listen for songs | `speech.py` |
| 4.4 | Screen text; join repeats; find phrases split over two lines | `screen_text.py` |
| 4.5 | Qwen describes one frame for each shot | `scene.py` |
| 4.6 | One list in time order; compare speech with subtitles | `timeline.py` |
| 4.7 to 4.10 | Time parts, report page, one command | `parts.py`, `report.py`, `run.py` |
| - | Not built yet, and the report says so | `sound.py`, `judge.py`, `tips.py`, `close_look.py` |

### How to run it

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.venv\Scripts\python -m audit.run --video ..\samples\Tanishq2.mp4 --brand tanishq
.venv\Scripts\python -m audit.run --video tests\media\invented_ad.mp4 --brand atog --brief atog_halo_valentine --form form.example.json
```

Each run makes a folder in `runs`. Open its `report.html`.

Quick check without a full run (about 10 seconds; "15 passed"):

```powershell
.venv\Scripts\python -m pytest tests\unit\test_flow.py -q
```

The full command always uses the newest code, so today it also runs Phases 5 and 6. Your old Phase 4 report: `Invoke-Item runs\20261224-093452-tanishq\report.html`

### Runs

| Video | Length | Time | Found |
|---|---|---|---|
| Invented ad, ATOG | 24 s | 1.8 to 3.4 minutes | LOVE51 instead of LOVE15; label for 2 s instead of 7.9 s; the word "cure" |
| `Tanishq2.mp4` | 44 s | 8.8 minutes, with 16 pictures; about 1 minute more with all 22 | Speech and subtitles differ, for example "foam" and "home" |
| `Tanishq1.mp4` | 21 s | about 6 to 7 minutes | Possible words in the song: please listen |

All three say "Needs a person", as planned.

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 27 | One speech line lasted 9 seconds, so its time was not useful | A new line for each sentence, using the time of each word | Solved |
| 28 | Qwen "saw" a product and a plain box in an empty brown picture | These two answers are saved, but not shown as proof | Solved |
| 29 | Qwen copied subtitles instead of describing the picture | Clearer question; the answers are much better | Mostly solved, see 40 |
| 30 | Screen text was cut in two, so a banned phrase could be missed | Neighbouring pieces are also joined and searched | Solved |
| 31 | 28 waiting checks in one long list | Found problems come first; the rest is in closed groups | Solved. Phase 5 will answer more of them |
| 32 | Pictures take the most time, about 17 s each. Smaller pictures did not help | Use a server later, or fewer pictures | **Open** |
| 33 | The logo gives many wrong small readings, such as "EFORCES" | Logo readings now have their own closed list; the rules still search them | Solved in Phase 5. A few still slip through |
| 34 | The comparison of speech and subtitles also shows false differences | It is only a hint to listen, never a problem by itself | Accepted |

### The user's own run, 24 December 2026

`Tanishq2.mp4`, brand Tanishq, no brief and no form. Folder: `runs\20261224-093452-tanishq`.

- **Result:** no stage failed. "Needs a person", 0 must fix, 10 waiting, 0 of 10 checks finished, 8.9 minutes (pictures: 5.3 minutes).
- **Compared with frames from the video:** all 27 subtitle lines were read, and most picture descriptions fit. Nobody has checked the speech by listening yet.
- **Why 10 checks and not 8:** the earlier run had a form that said Instagram and India. Without a form, the tool also adds the YouTube and TikTok checks. This is the safe choice.

| # | Problem found | Plan | Status |
|---|---|---|---|
| 35 | Other brands are not flagged. "Chanel" is said at 0:36 with no warning. The saved Tanishq competitors are not used by any check | Qwen lists other brand names; the saved competitors are now one check | Solved in Phase 5 |
| 36 | Claims (health, money, largest brand, purity) are not checked; all wait for a person | Connect Qwen in `judge.py` | Solved in Phase 5. A person still confirms |
| 37 | "In association with Tanishq" is read, but the label check does not point it out | Show it to the person, who decides if it is enough | Solved in Phase 5 |
| 38 | Two words look misheard: "foam" (home, 0:24) and "go" (though, 0:02). The report lists both | A person listens | **Open** |
| 39 | Two false differences: "jewelry / jewellery" and "like / of fashion" (see 34) | Accept other spellings; leave out logo text | Solved |
| 40 | One picture answer still copied the subtitle, at 0:29 (see 29) | Blur the text in the copy that Qwen sees | Solved. At 0:29 it now says "Two women are seated in a crowd" |

The misread logo (33) and the slow pictures (32) were seen again. Both are still open.

---

## Phase 5. Full rule checks

### What was built

| Step | What | File in `brand-video-audit\audit` |
|---|---|---|
| 5.1 | Look-alike codes (L0VE15), codes said in two words, sponsor words such as "in association with" | `rules.py`, `rules\india.json` |
| 5.2 | Qwen checks each claim, 4 lines at a time. Any answer except a clear yes or "not about this" is asked again, line by line | `judge.py` |
| 5.2 | Other brand names, and the saved competitor list | `judge.py`, `brands.py`, `rules\other_brands.json` |
| 5.3 | Codes, labels and prices are read again, larger. The new reading counts only if most pictures agree | `close_look.py` |
| 5.4, 5.5 | AI answers and pictures always go to a person | `verify.py`, `rules.py` |
| 5.6 | Planted mistakes, tricks and near misses | `tests\models\planted.py`, `tests\unit\test_checks.py` |
| 5.7 | Three video lists: practice, limits, locked. Only practice has videos | `tests\video_sets.json` |

### Tests

| Test | Result |
|---|---|
| Automatic tests | 92 passed |
| 10 planted mistakes | 10 pointed out, none became a pass |
| Near misses | None became a must-fix |
| Claim lines, 4 together | 20 of 20, then 20 of 20 on new lines, 13 of 16 on hard lines. The second question was added because of the hard lines |
| Invented ad, full run | 4.1 minutes. LOVE51, short label, "cure", and "her back pain went away" |
| `Tanishq2.mp4`, full run | 10.3 minutes. "Chanel" at 0:36 and "In association with" |

All test lines are invented by us, so this is not an accuracy rate.

### How to check it

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.venv\Scripts\python tests\models\planted.py bad
.venv\Scripts\python tests\models\planted.py near
.venv\Scripts\python -m pytest tests\unit\test_checks.py -q
```

**Good result:** the first line finds the planted mistakes (10 of 10), the second has no must-fix, and the third says "21 passed". The first two take about 2 minutes each and need Ollama. Your old Phase 5 report: `Invoke-Item runs\20261224-104020-tanishq\report.html`

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 41 | With "does not cure" and "pain went away" in one group, Qwen missed the claim | Ask again, line by line | Solved in our tests |
| 42 | A hidden instruction in a line changed the answer for its group | The same second question | Solved in our tests |
| 43 | A misread word was listed as a brand, and Chanel was lost | Speech first; ignore words seen in one frame only | Solved |
| 44 | A closer reading gave half a line and replaced the full one | A shorter reading never replaces a line | Solved |
| 45 | Logo pieces such as "EFORCES" are still listed as brands sometimes | Such names now come last, marked "Small logo text, maybe misread" | Solved, 24 December. Still shown, so a real logo is not lost |
| 46 | Qwen marked a dark gallery as "may show sensitive content" | It is only a hint to look | Accepted |
| 47 | Claim checks took about 2 minutes for a short video; a long one could be stopped | Limit raised from 15 to 30 minutes | Not tested with a 2-minute video |

### Left

- Label Studio and the scoring packages are not installed. They need real, marked creator videos first.
- A real English creator ad with a promo code and an "Ad" label is still not tested.

### The user's own Phase 5 run, 24 December 2026

`Tanishq2.mp4`, brand Tanishq, no brief and no form. Folder: `runs\20261224-104020-tanishq`. No stage failed.

**Compared with Claude's run of the same video:** the same decision, the same 12 check results, and the same speech lines (11), screen texts (128) and picture descriptions (22). Only the time differs: 12.4 instead of 10.3 minutes. So the same video gave the same answer twice. This is one video, not proof for every video.

**What the 12 waiting checks are:**

| Group | Checks | Why they wait |
|---|---|---|
| Found, please confirm | 2 | "Chanel" at 0:36: the brand decides. "In association with" at 0:04: is it a good enough ad label? |
| Claims | 5 | Health, money, "largest brand", purity, investment. Qwen read 21 lines and noticed none, but it can miss one |
| A person must look | 4 | Label in the voice, and the paid settings of YouTube, Instagram and TikTok. The video cannot show these settings |
| A person must listen | 1 | No saved competitor was found, but only one speech reader was used |

**Where the time went:** pictures 5.5 minutes, claims 2.7, screen text 2.4, everything else about 1.8.

**Seen again:** "EFORCES" listed as a brand (45, solved after this run). Still open: "foam" and "go" probably misheard (38), slow pictures (32).

| # | Problem | Solution | Status |
|---|---|---|---|
| 48 | Without a form, the tool must keep the checks for all three platforms | Give a form with the platform and country; then only the right one stays | Works already |
| 49 | "A TATA PRODUCT" is listed as another brand, but Tata is Tanishq's own group | New brand fact `own_group`: Tata and Titan for Tanishq, Ceres Foods for Moi Soi | Solved, 24 December. Seen in a real run in Phase 6 |

---

## Phase 6. Tips and full report

24 December 2026.

### New models

Licences were checked before the download. All files are in `brand-video-audit\models` (122 MB), so `delete_cmds.md` needs no change.

| Model | Job | Licence |
|---|---|---|
| CED-tiny | Hears music | Apache 2.0 (its training code is GPL; we do not use it) |
| SigLIP 2, small copy | Finds pictures like the brand's photos | Apache 2.0 |
| DNSMOS | Hears noise behind the voice | MIT for code, CC BY 4.0 for the rest: credit Microsoft |
| UVQ | Picture quality score | **Not installed.** Needs PyTorch, and we do not show scores |

### What was built

| File | What it does |
|---|---|
| `audit/sound.py` | Where music plays; noise behind the voice |
| `audit/music.py` | Compares the music with the 11 form answers. Never says "allowed" |
| `audit/product.py` | Closest moments to the brand's photos and logo. Never says "same product" |
| `audit/parts.py` | Names the parts (hook, product, ending). Asks Qwen twice; keeps fixed parts if the answers differ too much |
| `audit/tips.py` | At most 5 ideas, and "what is good" |
| `audit/advice.py` | Fix table, order, creator message, `subtitles.srt` |
| `templates/en/sentences.toml` | All ready-made sentences. AI does not write them |

**Brand photos** go in `brands\photos\BRAND\PRODUCT\` (the same product name as in the form), logos in `brands\photos\BRAND\logo\`.

### Tests

| Test | Result |
|---|---|
| Unit tests | 114 passed (92 old, 22 new) |
| Tips never change the decision | Passed, with 50 false tips and with a failed tips stage |
| Creator message hides unconfirmed AI answers, open checks and AI ideas | Passed |
| Music, 7 clips | 4 with music: 0.42 or more, except the last 2 seconds of one clip. 3 without: 0.03 or less |
| Small photo model against the full one, 20 frames | Both: right frame first 16 times, in the first three 20 times |
| Mirrored piece of a necklace frame as "brand photo" | The right shot came first |
| Invented ad, full run `20261224-112945-atog` | 7.1 min. The same 4 problems as in Phase 5 |
| `Tanishq2.mp4`, full run | The same findings as in Phase 5, and music from 0:00 to 0:43 |

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 50 | DNSMOS called the professional Tanishq2 sound bad, because music plays under the voice | The voice check runs only when no music plays | Solved. Voice with music is not checked |
| 51 | Qwen with fixed settings would always agree with itself | The second question lists the names in the opposite order | Works: agreed on 8 of 11 and 5 of 7 lines |
| 52 | An incomplete form could stop the whole rules stage | Only the music check fails, and it waits for a person | Solved |
| 53 | A corner logo counted as "says the topic at the start" | Logo text is left out of this question | Solved |
| 54 | The PC ran low on memory (0.4 GB free) and the second audit was stopped at the pictures | Unloaded the model and continued from that stage | Worked, but **can happen again**. Close other programs before an audit |
| 55 | Claude continued the later steps before the pictures were ready, so one report was wrong | Deleted it and ran the steps again in order. `tests/models/rerun.py` now stops at the first failure | Solved |

### How to check it

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit

# Quick checks: "22 passed", then where music is heard (a few seconds)
.venv\Scripts\python -m pytest tests\unit\test_tips.py -q
.venv\Scripts\python tests\models\try_sound.py ..\samples\Tanishq1.mp4

# Full run
.venv\Scripts\python -m audit.run --video ..\samples\Tanishq1.mp4 --brand tanishq

# Open the report
Invoke-Item (Get-ChildItem runs -Directory | Sort-Object Name | Select-Object -Last 1 | Join-Path -ChildPath report.html)
```

**Look for:** "What is good", "Ideas for each part", "Message for the creator", the subtitle file (only if speech was read), and the music line under "Found, please confirm".

A finished Phase 6 report, without waiting: `Invoke-Item runs\20261224-113652-tanishq\report.html`

### Not tested, or left

- No real brand photo or logo was given, so product matching was only tried with pieces of the video itself.
- Nobody has approved the sentences. After reading them, write a name in `approved_by` in `sentences.toml`.
- The limits (silence, long shot, reading time, noise) are starting values. No creator has judged the ideas.
- Later on the same day, the ideas became "Improvement areas". See [that section](#improvement-areas-an-addition-to-phases-6-and-8).
- The voice-noise limit was only tried on invented noise and a few short clips.
- No real must-fix has appeared yet: no confirmed rule was clearly broken. The must-fix message is tested only with invented data.

### The user's own Phase 6 run, 24 December 2026

`Tanishq2.mp4`, brand Tanishq, no brief and no form. Folder: `runs\20261224-122118-tanishq`. 11.7 minutes, in one go. No stage failed, and memory was enough this time.

**Compared with Claude's run (`20261224-113652-tanishq`):** a script compared both reports. Everything is the same: decision, 13 check results, all lines read, parts, message and subtitles. Only the times differ. This shows that the tool repeats itself; it does not prove that every reading is right.

| Found, please confirm | What a person must do |
|---|---|
| Music, 0:00 to 0:43 | Ask for the track, the licence, the dates and the platforms |
| "In association with", 0:04 | Decide if this is a good enough ad label |
| Chanel, 0:36 (and "EFORCES", maybe misread) | Ask the brand if naming Chanel is allowed |

The other 10 checks also wait: 5 claims, 4 label and platform settings, and 1 to listen for competitors.

**Still not right or not known**

- "go" (0:02) and "foam" (0:24) are probably misheard; the screen says "though" and "home" (problem 38). Both lines are marked `[CHECK]` in the subtitle file.
- No idea was given for this video at that time. (Since the improvement areas: one idea, about the ending.) Nothing passed our limits: no long silence, no shot of 8 seconds or more, and the volume is good.

| # | Problem | Solution | Status |
|---|---|---|---|
| 56 | The message says "before you post", but this video is already public. Without a form, the tool treats every video as a draft | Give a form with `"state": "published"` | Works already |

### The user's own Tanishq1 run, 24 December 2026

`Tanishq1.mp4`, brand Tanishq, no brief and no form. Folder: `runs\20261224-124435-tanishq`. About 6 minutes. No stage failed.

| Found | Time | What a person must do |
|---|---|---|
| Music | 0:00 to 0:21 | Ask for the track, licence, dates and platforms |
| "De Beers Group" on the screen | 0:17 | Ask Tanishq if naming this group is allowed |
| Maybe words in the song | 0:04, 0:08, 0:12 | Listen. The tool did not use them as proof |

- **Idea:** no sound for the last 1.6 seconds (0:19). Trim it, unless the pause was wanted.
- **No subtitle file and no named parts.** That is right: no normal speech was read.
- **Small mistakes:** "natural Diamønds" is a misread logo, and the report marks it as maybe misread. The music time says 0:21, but the sound stops at 0:19, because music is checked in pieces of 4 seconds.

---

## Phase 7. API and database

24 December 2026. Nothing new was downloaded.

### What was built

| Step | What | File in `brand-video-audit\api` |
|---|---|---|
| 7.1 | Database in one file, `data\app.sqlite3`. Facts, rules, briefs, reviews and decisions can only be added, never changed | `schema.sql`, `db.py` |
| 7.2 | Brands, rules and the sample brief copied in once: 3 brands, 62 facts, 28 rules, 28 questions, 1 brief | `seed.py` |
| 7.3 | A queue: one audit at a time. After a restart it continues from the last finished step | `jobs.py` |
| 7.4 | The same video with the same details gives the saved result at once. A broken audit is never given back | `main.py`, `..\audit\cache.py` |
| 7.5 | The addresses that the website will use: brands, upload, progress, report, message, subtitles | `main.py`, `uploads.py` |
| 7.6 | A person says "problem" or "not a problem". Then the decision, report and message are made again. Sign-off | `main.py` |
| 7.7 | "Re-check needed" when a brand fact, rule or file changes. Delete a video | `main.py` |

**Good to know**

- **Two ways to run, two sources:** the API reads brands from the **database**. The old PowerShell command (`audit.run`) still reads the files in `brands`. A change in one does not change the other.
- Audits made with the old command are not in the database.
- Only this PC can use the API, and other websites are refused. There is no login yet (Phase 12), so a typed name is not proof of who signed.
- Deleting a video removes the video, sound, pictures and logs. The report text, reviews and decisions stay in the database. Uploaded proof files stay too.

### Commands for Phase 7

**Window 1: start the server.** Leave this window open.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

It is ready when you see "Uvicorn running on http://127.0.0.1:8000". To stop it, press `Ctrl+C`.

**Window 2: use it.** Run these in order.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
$api = "http://127.0.0.1:8000/api/v1"

# Is everything ready? All lines should say True
(Invoke-RestMethod "$api/health").checks

# Upload a video
$new = curl.exe -s -F "video=@..\samples\Tanishq1.mp4" -F "brand=tanishq" "$api/audits" | ConvertFrom-Json
$id = $new.audit_id
$new

# Progress. Run it again until status says "done"
Invoke-RestMethod "$api/audits/$id" | Select-Object status, steps_done, steps_total, error

# When it is done: open the report, and read the creator message
Start-Process "$api/audits/$id/media/report.html"
Invoke-RestMethod "$api/audits/$id/creator-message"

# All audits in the database
Invoke-RestMethod "$api/audits" | Format-Table id, status, decision, video
```

**With a form and a brief:** `curl.exe -s -F "video=@tests\media\invented_ad.mp4" -F "brand=atog" -F "brief=atog_halo_valentine" -F "form=<form.example.json" "$api/audits"`

**Test page with buttons:** open `http://127.0.0.1:8000/docs` while the server runs. It loads its design from the internet.

**Check the code**

```powershell
.venv\Scripts\python -m pytest tests\unit\test_api.py -q      # about 40 seconds, "16 passed"
.venv\Scripts\python tests\models\try_api_restart.py         # about 1 to 2 minutes, "20 of 20 passed"
```

### Tests

| Test | Result |
|---|---|
| All unit tests | 130 passed (114 old, 16 new) |
| Program killed inside each of the 19 steps, and while saving | 20 of 20 continued and finished. No finished step ran twice. Invented answers in place of AI |
| Real AI models: server killed during the pictures step of the invented ad | No AI program stayed behind. After the restart it continued from the pictures and finished, with the same 4 findings as before |
| Same upload again | Saved result in about 5 seconds |
| Review, message, sign-off refused, delete | Worked |
| Wrong files, made-up names, other websites | All refused |

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 57 | The installed queue package does not allow the usual way to make a queue | Used its new way, from its own documentation | Solved |
| 58 | After deleting a video, the same upload gave back the old audit without a video | A deleted video's audit is never the saved result | Solved, found by a test |
| 59 | When a person confirmed a music or brand-name problem, the message said only "A person decides" or "Wait" | It now says what to send or take out | Solved |
| 60 | Changing the never-say list alone does not make the tool search for those words | The API says so when you save the list. Since Phase 8, "Add never-say words" on the brand page saves both | Solved for the website |
| 61 | The server and the old command can run together and fill the memory | Do not run both at the same time | **Open** |

### Not tested, or left

- A restart of the whole PC. Only the program was killed.
- A full audit of Tanishq1 through the API was done later, in Phase 8.
- `drafts` and `compare` (second draft) were added in Phase 9.
- MarkGrid must decide how long videos are kept. Now they are never deleted automatically.

---

## Phase 8. Website

24 December 2026. The website is in `brand-video-audit\web`. It runs only on this PC.

### What was built

| Step | Page | What it does |
|---|---|---|
| 8.1 | - | Started from a copy of `creator-audit-app\frontend` (the original is unchanged). The old brand files were not copied, because they were in a public folder. Most pages were written new |
| 8.2 | **Check a video** | Brand, draft or published, video, brief, post details, music questions and proof files. Then a progress page with all 19 steps. **Music changed on 25 December:** see "Shorter music part" |
| 8.3 | **Result** | Decision, video, problems with a play button at the right time, ideas, creator message with a Copy button, subtitles, and what the tool could not read |
| 8.4 | **Brands** | Facts with "Correct", never-say words, questions, files and rules |
| 8.5 | On the result page | "Yes, a problem" or "No problem" (with a reason and a name), one answer for several ticked checks, and sign-off. **Changed on 25 December:** see "Plain questions on the result page" |

New packages, all free: Next.js 16.5.3, React, Tailwind, lucide icons, and playwright-core for the test. They are in `web\node_modules` (549 MB). npm knew no security problem in them on this day.

### Commands for Phase 8

**Start everything**

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.\start.cmd
```

You can also double-click `start.cmd`. Two windows open, and then the browser at `http://127.0.0.1:3000`. **Close both windows to stop.** If you close them during an audit, the audit continues at the next start.

**Check that both parts are running**

```powershell
(Invoke-RestMethod http://127.0.0.1:8000/api/v1/health).checks
(Invoke-WebRequest http://127.0.0.1:3000 -UseBasicParsing).StatusCode     # 200 means the website works
```

**Try it yourself**

1. Choose **Check a video**, brand Tanishq, "Already published", and `samples\Tanishq1.mp4`. Then **Start the check**.
2. Wait about 6 to 9 minutes. You can close the page, but not the two windows.
3. On the result page, click a time, for example 0:17. The video moves there.
4. Choose **Start answering**, and answer one question at a time. The count at the top changes, and the message too when there is a problem.
5. Answer all the questions. Then sign-off opens.

**Test the website** (about 1 to 2 minutes; the website may stay open; it should say "58 checks passed")

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit\web
npm run test:flow
```

**After a change in the website's code:** `npm run build` in the `web` folder.

### Where a website audit is saved

Everything is in `D:\Video-Influencer-Audit\brand-video-audit`. The database is **SQLite**: one file, only on this PC.

| What | Where |
|---|---|
| Result, answers, decisions, sign-off | Database `data\app.sqlite3` |
| The uploaded video | `data\videos\` (with a random name). The database keeps only its name and place |
| Frames, sound, lines, music, report and a copy of the video | `runs\DATE-TIME-BRAND-xxxx\` |

### Tests

| Test | Result |
|---|---|
| Unit tests | 131 passed |
| Browser test: upload, progress, result, review, sign-off, saved result, brand page, re-check, phone size, delete, stopped engine. Invented answers in place of AI, temporary database | 28 of 28 passed |
| Real AI models: `start.cmd`, then `Tanishq1.mp4` uploaded through the website | Finished in about 9 minutes (other tests ran at the same time). Same 2 findings as the user's run: music, and "De Beers Group" at 0:17. No errors on the page |

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 62 | The old website used a version of Next.js with known security problems (1 critical, 2 high) | Used the newest version. The old website still has the problem | Solved here |
| 63 | A deleted video could still be played, because the browser kept a copy | The browser may no longer keep videos and pictures. The page says that the video is deleted | Solved, found by the browser test |
| 64 | The message for a published video said "before you post" | New sentence: "before you change the post" | Solved, found with the real run |
| 65 | `start.cmd` without `.\` does not work in PowerShell | Write `.\start.cmd` | Solved |
| 66 | Found by the user: "Confirm problem (all 5)" and "Not a problem (all 5)" looked like answers that were already given. Answered checks also moved away without a word | Now a question, "Is there a problem?", with "Yes, a problem" and "No problem". Same answer for several: tick them first. The page counts the answers and keeps them under "You answered" | Solved |
| 67 | Saving one answer cleared a half-written answer in another check | The page keeps it now | Solved, with a test |

### Not tested, or left

- **A new person using it without help.** This is the "done when" of Phase 8. You or a colleague must do it.
- Adding real brand photos, a brand PDF or proof files through the website. The API tests cover uploads; the browser test does not.
- Only Chrome was tested.
- There is no login (Phase 12). A typed name does not prove who signed.
- Audits made with the old `audit.run` command are not on the website.

---

## Phase 9. Second draft

24 December 2026. **Draft 1** is the first video of a creator. **Draft 2** is the corrected version of the same video.

### What was built

| Step | What it does |
|---|---|
| 9.1 | Button **Upload the new draft** on a finished result. Brand, brief, answers and proof files stay the same. The caption can be changed |
| 9.2 | The new video gets the full normal check, all 19 steps |
| 9.3 | Each problem and open question of draft 1 gets a status. The code is `audit\compare.py`. It uses no AI |
| 9.4 | **Compare** page: both videos side by side, the four statuses, and the changed words marked |

| Status | When |
|---|---|
| **Still open** | The problem, or the same words, are still in the new video |
| **New** | A problem that draft 1 did not have. The page says why it is new |
| **Cannot check** | No proof. A person looks and answers on the same page |
| **Fixed** | With proof only: all was read, no similar words, and the picture or sound really changed. Or a person confirmed it |

- The Compare page never changes the decision. "All fixed" does not mean "ready".
- **"Fixed" will be rare without a person.** Speech has only one reader, so a person must listen. AI answers always need a person too.
- New package: `diff` 9.0.0 (jsdiff, free), in `web\node_modules`. It marks the changed words. npm knew no security problem in it.

### Commands for Phase 9

**1. Start the website again, to get the new pages.** Close both website windows first. The first start builds the pages, so it takes a little longer.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.\start.cmd
```

**2. No corrected video? Make a pretend one:** the first 20 seconds of Tanishq2. This takes a few seconds.

```powershell
ffmpeg -i ..\samples\Tanishq2.mp4 -t 20 ..\samples\Tanishq2_draft2.mp4
```

**3. Try it**

1. Open your `Tanishq2.mp4` result on the website. Choose **Upload the new draft** at the bottom.
2. Choose `samples\Tanishq2_draft2.mp4`, then **Check the new draft**. It took 7 minutes in our test.
3. On the result page, choose **See what changed since draft 1**.
4. You should see music and "IN ASSOCIATION WITH" under **Still open**.

**4. Tests**

```powershell
# Only the comparison: about 15 seconds. It should say "25 passed"
.venv\Scripts\python -m pytest tests\unit\test_compare.py -q
```

The website test is the same as in Phase 8 (`npm run test:flow`, 54 checks).

### Where it is saved

| What | Where |
|---|---|
| Status and proof of each old problem | `data\app.sqlite3`, table `draft_links` |
| Which audit is the draft before this one | `data\app.sqlite3`, table `audits`, column `previous_audit_id` |
| Where each old finding is in the new video | `compare.json` in the audit folder of the new draft |

### Tests

| Test | Result |
|---|---|
| Unit tests | 157 passed, 25 of them for the comparison |
| Browser test with invented AI answers | 39 of 39 passed |
| The same video exported twice (4 qualities and sizes, with wrong readings and wrong human answers on purpose) | Never "Fixed" |
| "cures" changed to "helps cure", "curing", "can cure", "heals", or misread | Never "Fixed" |
| **Real AI models:** invented 9-second ad, exported again | Same video recognised. 0 fixed, 5 still open. 166 s |
| **Real AI models:** the corrected ad | It saw that "cures" and LOVE51 were gone and LOVE15 was there. 0 fixed until a person confirms. 146 s |
| **Real AI models:** `Tanishq2.mp4` from the website against its first 20 seconds, on a copy of the database | Music and "IN ASSOCIATION WITH" still open. 1 wrong "New" (problem 70, solved). 420 s |

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 68 | The old HTML report showed a step "pack: failed". It is only a data file, not a step | It is no longer in that list. Old reports still show it | Solved |
| 69 | A real problem after an open question in draft 1 was called "Cannot check" | It is now "New" | Solved, with a test |
| 70 | `@tanishqjewellery` was named as another brand, but it is Tanishq's own account | An account that starts with the brand's own name is left out | Solved; checked again with the real model |
| 71 | The reason for that "New" said that a person had answered "No problem". But that answer was about "Chanel" | The reason now says that the old answer was about other words | Solved, with a test |
| 72 | A person says "No problem" about draft 2, but the same words, picture or sound are still there | Not "Fixed": the page asks to check both drafts again | Solved, with a test |

### Not tested, or left

- **A real ad before and after a creator's changes.** We have none. Ask MarkGrid.
- Very small picture changes: LOVE51 and LOVE61 can look the same to the picture check. Then the answer is "Cannot check", not "Fixed".
- The limits for "same picture" and "same sound" are starting values.
- Answers are not copied from draft 1. A person answers the open questions again for draft 2.
- If the first video is deleted, no new draft can be added to it.
- Because the code changed, uploading an old video again makes a new audit, not the saved result.

---

## Improvement areas (an addition to phases 6 and 8)

24 December 2026. **Goal:** the creator knows what to make better in the video, where, why, and when it is done.

It is not a phase of its own. It adds to phases that already existed.

### Phase by phase

| Phase | Its part in the improvement areas | Status |
|---|---|---|
| 4. First full run | Gives the pictures, cuts, silence, volume, speech and screen text. All measurements use these | Already there, not changed |
| 6. Tips and full report | **The main part.** Before: at most 5 simple ideas. Now: seven measured areas, each with a reason and a "done when", and two AI areas: storytelling and audience fit | **Steps 1 and 2b built** |
| 7. API and database | Saves the areas together with the report. No new table | Works, code not changed |
| 8. Website | New "Improvement areas" section on the result page | **Step 1 built** |
| 9. Second draft | Compare the ideas of draft 1 and draft 2 | **Not built:** step 3 |
| 10. Languages | The name and the ending in Hindi and Telugu. Today: "Could not tell" | Not built |
| 11. Real tests | Check the limits (blurry, dark, too long) with real creator videos | Not done |

### The three steps

| Step | What | Status |
|---|---|---|
| 1. Measured checks | Seven areas: Good, Can be better or Could not tell | **Built,** 24 December 2026 |
| 2. AI ideas | Ideas for the hook, message and ending. The team approves each one before the creator sees it | Not built |
| 2b. Story and audience | Storytelling and audience fit from Gemini; backup: Qwen3 4B | **Built,** 25 December 2026; Gemini first since 29 December |
| 3. Learning | "Useful" and "Not useful" buttons; ideas compared between drafts | Not built |

### What is checked (step 1)

| Area | What is measured | "Can be better" when |
|---|---|---|
| The first seconds | When words or text start | Nothing for 3 seconds or more. AI may add that the topic is unclear |
| Brand and product name | When the name is first heard or read | Not found, or only in the second half |
| Picture quality | Blur and light in every saved picture, and the video size | Blurry or very dark for 3 seconds or more, or the short side is under 700 pixels |
| Sound | Volume, noise behind the voice, silence | Quieter than -23 LUFS, noisy, or silent for 1 second or more |
| Text on the screen | How long text stays; if the spoken words are shown | Too short to read, or most spoken words are not on the screen |
| Cuts and pace | The longest shot | A shot of 8 seconds or more |
| The ending | Words such as "link in bio", "shop now" or "use my code" in the last 6 seconds | No such words |

**Rules**

- An area never changes the decision and never stops a video. There is no score.
- **Good** only after a real measurement. If something could not be read: **Could not tell**.
- "Good" for the first seconds means that they start early, not that they are interesting.
- The creator's message gets at most 5 ideas. AI ideas are not in it.

### What was built

| File | What it does |
|---|---|
| `audit/improve.py` | **New.** Measures the pictures and makes the seven areas |
| `audit/tips.py` | Calls it, in the step "Collect ideas". There are still 19 steps |
| `audit/report.py`, `web/src/components/result.tsx` | Show the section in the HTML report and on the website |
| `templates/en/sentences.toml` | New sentences: 7 ideas, and "why" and "done when" for all 15 |
| `settings.toml` | The new limits, under `[tips]` |

Nothing new was installed. The section adds 2 to 6 seconds to an audit.

### How to check it

**A. On the website** (12 to 17 minutes for Tanishq2)

1. Close both website windows. Then start again, to get the new page:

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.\start.cmd
```

2. Open your `Tanishq2.mp4` result and choose **Run again**. An old result does not have the section.
3. On the new result, look for **Improvement areas**, under "Problems to fix".
4. You should see **The ending: Can be better**. Click the time to play that moment.

**B. The quick way, without a full audit** (about 2 minutes, because Qwen also answers the story questions). It works on a copy, so your saved audit does not change.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
$r = "$env:TEMP\improve-$(Get-Date -Format HHmmss)"
Copy-Item runs\20261225-183052-tanishq-3e1d $r -Recurse
.venv\Scripts\python -m audit.tips "$r"
.venv\Scripts\python -m audit.report "$r"

# The areas as a table
(Get-Content "$r\tips.json" -Raw -Encoding UTF8 | ConvertFrom-Json).data.areas | Format-Table title, state, note -Wrap

# The full report, with the new section
Invoke-Item "$r\report.html"
```

**C. Only the tests** (about 10 seconds; it should say "19 passed")

```powershell
.venv\Scripts\python -m pytest tests\unit\test_improve.py -q
```

**Where it is saved:** `tips.json` in the audit folder, under `data` > `areas`; and in the report in `data\app.sqlite3`.

### Results on real videos (copies of saved audits)

| Area | Tanishq2 (44 s, talk) | Tanishq1 (21 s, song) |
|---|---|---|
| The first seconds | Good | Good |
| Brand and product name | Good | Good |
| Picture quality | Good | Good |
| Sound | Could not tell: music plays | **Can be better:** no sound for 1.6 s at 0:19 |
| Text on the screen | Good | Could not tell |
| Cuts and pace | Good | Good |
| The ending | **Can be better:** the last 6 s do not tell people what to do | Could not tell: the words were not fully read |

### Tests

| Test | Result |
|---|---|
| Unit tests | 176 passed, 19 of them for the areas |
| Browser test with invented AI answers | 41 of 41 passed |
| Blur: real pictures against copies that we blurred | Real: 0.40 or less. Blurred: 0.68 or more. Limit: 0.6 |

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 73 | "I think I **try** to balance it" was counted as asking people to do something | Only clear phrases count now, such as "try it" or "shop now" | Solved, with a test |
| 74 | A simple sharpness number depended on what was in the picture | We measure how much detail is lost after one more blur | Solved; tested on 2 real videos only |

### Not tested, or left

- A complete new audit was run from the website on Tanishq2 (`20261224-170236-tanishq-01b9`). It gave the same seven areas as the table above. No other real video has had a full run with this section.
- The limits for blurry and dark are first guesses. A grainy picture can hide blur.
- Shaky video, bad colours and text behind the app's buttons are not measured.
- Nobody has approved the new sentences. They are in `templates\en\sentences.toml`.
- No creator has said yet if the ideas are useful.

---

## Plain questions on the result page (an addition to phase 8)

25 December 2026. The user looked at the Tanishq2 result and could not understand it. "Needs a person" and "Found, please confirm" were the tool's words, not a reader's words.

### What changed

| Before | Now |
|---|---|
| "Needs a person" | "Not ready yet: 12 questions for you", why, and a **Start answering** button |
| Three counts that looked alike | One line: "0 of 12 questions answered" |
| "Found, please confirm" and five more cards | One question at a time: "Question 3 of 12: Is Tanishq okay with “Chanel” being in this video?" |
| "Yes, a problem" / "No problem" for everything | Answers that fit the question, each with what it will do |
| No way to say "I don't know" | **I don't know**: the question stays open, and the page says whom to ask. It is never a pass |
| A written reason was needed for each check | The words that were clicked are saved as the reason. A note is possible |
| Rule source and technical text everywhere | Behind "Why are we asking?" |
| Numbers table at the top | At the bottom, under "Details" |

**The order now:** result, questions, problems to fix, improvement areas, creator message, details.

> **Changed again on the same day:** fewer questions, and "Not yet: 3 things to confirm". See [the newer section](#only-relevant-questions-and-the-go-live-answer-first-an-addition-to-phases-5-8-and-9). That change does need "Run again".

**Not changed:** the checks, the rules, the decision and the database. "Needs a person" is still the saved decision; the page only shows it in other words. Old audits get the questions too, without running again.

**Taken out:** ticking several checks and giving one answer. Every question now has its own answers.

### Where it is

| File | Job |
|---|---|
| `brand-video-audit/api/questions.toml` | **All question words. A person can edit them here**, then restart the engine |
| `brand-video-audit/api/questions.py` | Picks the right question for each check |
| `brand-video-audit/web/src/components/questions.tsx` | The question box |
| `brand-video-audit/web/src/components/result.tsx` | The page and its order |

### How to check it

1. Close both website windows (engine and website). Then start again. The first start takes about a minute longer, because the website is prepared again:

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.\start.cmd
```

2. Open **Audits**, then your last `Tanishq2.mp4` result. **"Run again" is not needed.**
3. Choose **Start answering**. Try one "I don't know": the count stays the same.
4. Choose a wrong answer on purpose. It appears under "Problems to fix". Use **Change my answer** to correct it.

Only the question tests (a few seconds; it should say "9 passed"):

```powershell
.venv\Scripts\python -m pytest tests\unit\test_questions.py -q
```

### Tests

| Test | Result |
|---|---|
| Unit tests | 185 passed, 9 of them for the questions |
| Browser test with invented AI answers | 46 of 46 passed |
| A copy of the real audit `20261224-170236-tanishq-01b9` | All 12 checks show a plain question |

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 75 | Found by the user: a reader does not know what to confirm | Plain questions, one at a time | Solved in the page; a new person must still try it |
| 76 | "Change my answer" showed the two answers in the other order, so a wrong click was easy | The same order everywhere | Solved, with a test |
| 77 | The browser test stopped two times at the progress page | The page was right, but the first audit started slowly and the test waited only 10 seconds. It now waits 40, like the other audit steps | Solved; passed two times after that |

### Not tested, or left

- **No new person has tried the page yet.** This is the real test.
- "I don't know" is not saved. After a page reload, the question is simply open again.
- A brief with many rules gives many questions: the invented ATOG ad has 36.
- `report.html`, the file from the PowerShell command, still has the old words.
- The brands and a lawyer have not approved the question words.

---

## Shorter music part on "Check a video" (an addition to phase 8)

25 December 2026. The user asked if the 11 music questions are really needed. The topic is needed: the tool can hear music, but it cannot know if there is permission. But the form asked too much at once.

### What changed

| Before | Now |
|---|---|
| "Yes" opened 10 empty boxes | "Yes" opens one question: **Do you have the licence details?** |
| No way to say "not yet" | **Not yet, I will ask the creator:** nothing to fill in, and a message for the creator with a Copy button |
| All questions looked equally important | 6 main questions. The 4 that no check uses are under "More details (not needed)" |
| "Is it allowed in paid ads?" was always asked | Hidden when "Will it be a paid ad?" is "No" |
| Music licence and proof for claims together | Proof for claims has its own part, 4 |

- **"Not yet" is never a pass.** The question "Is there permission to use this music?" stays open in the result.
- The database and the 11 answers are the same as before. Old audits still work.
- `audit/music.py` was changed too: it no longer asks about paid ads when the post is not one. Because this is engine code, the next upload of an old video makes a new audit once, and not the saved result.

### How to check it

1. Close both website windows, then run `.\start.cmd` in `brand-video-audit`. The website is prepared again, so this start takes longer.
2. Choose **Check a video**, and go to **3. Music**. You do not need to upload anything.
3. Choose "Yes", then "Not yet, I will ask the creator". You should see the message.
4. Choose "Yes, I have them". You should see the main questions.
5. In part 2, set "Will it be a paid ad (boosted)?" to "No". The paid ads question goes away.

### Tests

| Test | Result |
|---|---|
| Unit tests | 186 passed, 1 of them new |
| Browser test | 51 of 51 passed, two times; 5 of them new |

### Not tested, or left

- No real creator has received the message yet.
- After an audit has started, licence details cannot be added to it. Answer the music question in the result, with a note, or upload the new draft with "More music proof".
- The form in the PowerShell command (`form.example.json`) is unchanged.

---

## Only relevant questions, and the go-live answer first (an addition to phases 5, 8 and 9)

25 December 2026. The user said that most questions were not relevant. Checked against `updated_ai_influencer_video_audit_questions.md`: that is right. The file says to use only what is relevant to the video (Q7) and to send only unclear things to a person (Q15, Q29). The tool also asked when it had found nothing.

### What changed

| Change | Now |
|---|---|
| **1. Fewer questions** | A person is asked only if something was found, is unclear, or could not be checked |
| **2. One ad question** | "Is this a paid video? If yes, is it clear that it is an ad?" The voice and the platform label are reminders under "Before posting" |
| **3. Go-live first** | "Can it go live? Not yet: 3 things to confirm", and "What to improve" right below |
| **4. Five areas (Q28)** | Compliance, brand and campaign, product accuracy, content quality, creative quality. States, no scores |
| **5. How serious (Q19)** | Critical, High, Medium or Low on each question and problem. Ideas are the optional level |

### What happens to the other checks

| State | Meaning | Where on the page |
|---|---|---|
| Nothing found | The search finished and found nothing. **Never called a pass** | "Checked, nothing found" |
| Not all words were read | One question, "Please listen", covers all of these | "Nothing found, but not all words were read" |
| Reminder | A video cannot show it, such as a post setting | "Before posting" |
| Note | Found, but it looks normal, such as "Tanishq X De Beers Group" on the end card | "Good to know" |

A person can still mark any of them as a problem.

### Safety

- **Sign-off needs a tick:** "I watched the whole video with sound". AI can miss a claim (13 of 16 hard lines right in our small test).
- A check that failed, or a reader that did not run, is still asked.
- If a check was a real problem in the last draft, it is asked again in the new draft, also when nothing is found.
- "Nothing found" and rules that nobody approved never prove "Fixed".

### Result on the two real videos (copies; only the check steps ran again)

| Video | Questions before | Now |
|---|---|---|
| Tanishq1 | 11 | 3: music, paid or ad label, please listen |
| Tanishq2 | 12 | 3: music, paid or ad label, "Chanel" |

### Where it is

| File | Job |
|---|---|
| `brand-video-audit/audit/sort_out.py` | Decides what is asked and what is only shown. No AI |
| `brand-video-audit/audit/decide.py` | The new state "quiet": it does not block, and it is not counted as finished |
| `brand-video-audit/audit/judge.py` | Finds a partner card (our brand, an "X" and another name at the same moment) |
| `brand-video-audit/web/src/components/result.tsx` | The new top box, the five areas and the lists |

### How to check it

1. Close both website windows, then run `.\start.cmd` in `brand-video-audit`.
2. Open Tanishq1 and choose **Run again** (about 6 minutes). **This time it is needed:** the checks changed, and an old result keeps its old questions.
3. You should see "Not yet: 3 things to confirm".

Only these tests (a few seconds):

```powershell
.venv\Scripts\python -m pytest tests\unit\test_sort_out.py -q
```

### Tests

| Test | Result |
|---|---|
| Unit tests | 201 passed |
| Browser test | 53 of 53 passed |

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 78 | Found by the user: questions about things that are not in the video | The five changes above | Solved |
| 79 | In a second draft, "nothing found" could have hidden an old problem | Old problems are always asked again | Solved, with a test |
| 80 | A rule that nobody approved could have proved "Fixed" | It now says "Cannot check" | Solved, with a test |

### Not tested, or left

- A full new audit of Tanishq1 worked (6.8 minutes, 3 questions). Later the user ran Tanishq2 in full on the website (run 12): 3 questions, about 18 minutes.
- The partner card was tested on one real video. A competitor beside an "X" would also become a note, so read "Good to know".
- The tool cannot tell if the creator is honest. Story and audience fit came later: see the next section.

---

## Storytelling and audience fit, with a Gemini switch (Improvement areas, step 2)

Built on 25 December 2026. Only ideas: they never change the go-live answer.

> **Changed on 29 December 2026:** Gemini is now the main viewer for this and for all of Qwen's other work. This section tells how it was on 25 December. For today, see [Gemini as the main viewer](#gemini-as-the-main-viewer-29-december-2026).

### What it does

| Area | Points | What it needs |
|---|---|---|
| **Storytelling** | 6: a curious start, a problem or feeling, one clear message, the product in the story, an ending, a next step for the viewer (added 29 December 2026) | At least 12 words in the video |
| **Audience fit** | 3: the topic, a moment from their life, words and tone | "Who is this video for?" on "Check a video" |

- The page says "3 of 5 points found". Each "Yes" shows the line and the time, except "Words and tone": there, "Yes" means that no unsuitable line was found.
- Each point is **Yes**, **Not found** or **Not sure**. AI must give the same answer twice, or it is "Not sure".
- No audience given? Then the brand's saved audience is used, and the page says that nobody confirmed it. ATOG's saved audience is marked "check", so it is not used.
- AI's ideas are not put in the creator's message.

### The switch: Qwen or Gemini

| | Qwen (25 December) | Gemini |
|---|---|---|
| Where | This PC, free | Google. Free plan or paid |
| How | Reads our speech and screen text | Watches the whole video with sound |
| Tested | Yes | **Only with invented answers. No real call was made: there is no key** |

How to use Gemini (step 3 is already done since 29 December):

1. Make a key in Google AI Studio.
2. Save it as one line in `brand-video-audit\gemini_key.txt`. Git ignores this file. Do not send the key to anyone.
3. In `brand-video-audit\settings.toml`, under `[story]`, write `provider = "gemini"`.
4. Close both windows and run `.\start.cmd`.
5. On "Check a video", tick **"This video may be sent to Google"**. Without the tick, the video stays on this PC and Qwen is used.

**Run again** on an audit without that tick uses Qwen. Upload the video again to use Gemini.

If Gemini fails (no key, no internet, limit reached), Qwen answers and the page says so. After the check, the tool asks Google to delete the video. Google deletes it after 48 hours anyway.

### Test with Qwen

| Video | Story | Audience fit |
|---|---|---|
| Invented: a good story | 4 of 5 found | 3 of 3 found |
| Invented: a flat product list | 0 of 5 found | Can be better |
| Invented: a video for gamers | Not for this audience, found correctly | Can be better |
| Invented: difficult words | 4 of 5 found | The difficult line was found |
| Tanishq2 | 3 of 5 found, 2 not sure | 2 of 3 found, 1 not sure |
| Tanishq1 | Could not tell: too few words | Could not tell |

This adds about 1 minute to an audit. A complete new audit of Tanishq1 (25 December, in a test folder): all 19 steps done, 6.8 minutes, 3 questions. The user's full run of Tanishq2 (run 12) gave storytelling 3 of 5 and audience fit 2 of 3.

### Where it is

| File | Job |
|---|---|
| `brand-video-audit/audit/story.py` | The questions, the double check and the result |
| `brand-video-audit/audit/gemini.py` | The only file that talks to Google |
| `brand-video-audit/templates/en/sentences.toml` | The words on the page |
| `runs\AUDIT\tips.json` | The saved result, under `areas` |

### How to check it

1. Close both website windows, then run `.\start.cmd`.
2. Open Tanishq2 and choose **Run again** (about 16 minutes).
3. Look at **Improvement areas**: "Storytelling" and "Audience fit" are the last two.

Only these tests (a few seconds, in `brand-video-audit`):

```powershell
.venv\Scripts\python -m pytest tests\unit\test_story.py -q
```

Tests now: 218 unit tests and 54 website checks passed.

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 81 | Qwen called a graphics card "the product" of a ring brand | If our name is never read, that point is "Not sure" | Solved, with a test |
| 82 | A "No" from Qwen was sometimes wrong | It must say no twice | Better, not perfect |
| 83 | The Gemini switch could send client videos to Google | A tick is needed for each video | Solved, with a test |
| 84 | The website test was slow: it asked the real Qwen | The test uses invented answers | Solved |

### Not done

- **Authenticity:** AI cannot tell if a creator is honest. Hints would need 3 to 5 older videos.
- The small test above is not a measure of accuracy. People must compare it with their own opinion on real ads.
- Speech in Hindi or Telugu: "Not sure" instead of "Not found".

## Documents updated (26 December 2026)

- **Done:** all documents were compared with the finished work. Eight had old lines and were corrected: `summary.md`, `process.md`, `README.md`, `phasing.md`, `chart.md`, `execution.md`, `architecture_structure.md` and `tool_models.md`. No code was changed.
- **New:** the reading order for a new person is at the end of `summary.md`.
- **Problem 85:** some documents still said "not built" after the build. **Solution:** `README.md` and `process.md` are the files to trust, and the older plans now say so. **Solved.**

## Tools checked against the code (27 December 2026)

- **Done:** all 42 entries in `tool_models.md` were compared with the code and the installed packages. Each now has a status: 29 used now, 10 planned, 3 not used (UVQ, Hypothesis, axe-core). No code was changed.
- **Problem 86:** `tool_models.md` listed some planned tools as if we use them (shadcn/ui, axe-core, Hypothesis), and gave wrong jobs for SciPy, RapidFuzz and difflib. **Solution:** corrected from the code. **Solved.**

### Two unused packages removed (27 December 2026)

- **Asked by the user:** Babel and Hypothesis were installed in Phase 1 because the first plan had them, but no code used them.
- **Done:** uninstalled both, and `sortedcontainers`, which only Hypothesis needed. They are also out of `requirements.in` and `requirements.lock`.
- **Kept:** RapidFuzz (5 code files) and difflib (2 code files, part of Python). The tool uses them in every audit.
- **Checked:** all 218 code tests passed after the change.
- **If Phase 10 needs Babel:** add it to `requirements.in` again.

## Script for explaining the dashboard (28 December 2026)

- **Executed:** made [`script.md`](../script.md), a talk for a senior who does not know the project. For each dashboard section it says what to say, where the input comes from, and where the output goes. It was written from the code and from run 12 (Tanishq2).
- **Added after that:** six more flowcharts (7 in total), only where something flows or branches.
- **Seen, not changed:** the progress page still says "6 to 14 minutes", but run 12 took about 18 minutes.
- No tool code was changed.

## Notes for each picture, and a README for the tool folder (28 December 2026)

- **Executed:** 13 short notes in [`images/`](../images/), from `1.md` to `12.md` (5 has two: `5A.md` and `5B.md`). Each explains one part of the result page, with a flowchart of the files.
- **Executed:** made [`brand-video-audit/README.md`](README.md): how to start, how it works, folders, tools, setup and tests.
- **Checked:** the main files and folders named in the README exist. Its commands were taken from this file and were not run again.
- No tool code was changed.

## Gemini as the main viewer (29 December 2026)

Asked by the user, in two steps on the same day: first Gemini as a second reader beside Qwen, then **Gemini as the main viewer with Qwen as the backup**. No tool or model was removed.

### What changed

| Job | Main | Backup |
|---|---|---|
| Pictures | Gemini | Qwen3-VL 2B |
| Claims, other brands, names of the parts, clear opening | Gemini | Qwen3 4B |
| Storytelling and audience fit | Gemini | Qwen3 4B |
| Speech, screen text, music, product photos | Our own tools, always | None |
| Decision | Our code, then a person signs off | None |

- **Qwen does the work** without a key, a tick or internet, when a limit is reached, or when Gemini gives only half an answer.
- **Our tools check Gemini:** brands (with a second look at the picture, also turned), spoken words and music.
- **An audit now has 21 steps.** New: `ask_gemini` and `watch`. Older sections of this diary say 19.
- **Each new draft needs its own tick** for Google.

### Where it is

| File | Job |
|---|---|
| `brand-video-audit/audit/ask_gemini.py` | Asks Gemini, checks that the answer is complete, and gives it to the other steps |
| `brand-video-audit/audit/watch.py` | Compares Gemini with our own tools |
| `brand-video-audit/audit/gemini.py` | The only file that talks to Google |
| `brand-video-audit/audit/run.py` | Runs Qwen only when it is needed (`uses_qwen`) |
| `brand-video-audit/settings.toml` | `[story] provider`: `"gemini"` or `"qwen"` |
| `runs\AUDIT\ask_gemini.json` and `watch.json` | The saved answer and the comparison |

### How to switch it on

1. Save the key as one line in `brand-video-audit\gemini_key.txt`. Do not send it to anyone.
2. Reload the page. A restart or `npm run build` is not needed for the key. After a change in `settings.toml`, close both windows and run `start.cmd` again.
3. Upload a video and tick **"This video may be sent to Google"**, if the client agreed.

### First real run (Tanishq2, 29 December 2026)

| | Qwen, 25 December | Gemini |
|---|---|---|
| Total time | 18.3 minutes | 5.6 minutes |
| Vogue | Misread as "EFORCES" | Found, confirmed by a second look |
| Chanel, at 0:36 | Found | **Forgotten.** Fixed afterwards |
| Storytelling | 3 of 5 | 5 of 5, maybe too generous |

**The fix:** Gemini also gets two small questions about only the words. Chanel was found in 6 of 6 tries, 1 to 3 seconds each. On a copy of this run, the question then named Chanel **and** Vogue. We chose this and not a second check by Qwen, because it needs no graphics card on a server.

**After the fix:** 252 code tests and 56 website checks passed.

### Tests before the first real run

- **245 code tests** and **56 website checks** passed, all with invented Gemini answers. After the website checks, one small memory fix was made (problem 91); only the code tests ran again.
- **Before the switch,** one real answer from Google AI Studio was used with the real Tanishq2 video: Vogue was confirmed by a second look, "foam" was shown beside "home", and the brand question named Chanel and Vogue.

### Problems

| # | Problem | Solution | Status |
|---|---|---|---|
| 87 | The Vogue logo in Tanishq2 was read as "EFORCES" | Gemini names the brand, then PaddleOCR reads the picture again, also turned | Partly: found in 2 of 3 real runs, see 103 |
| 88 | A second draft used the Google permission of the first draft | Each draft asks again | Solved, with a test |
| 89 | Because of 88, the same file with the same answers was no longer refused as a new draft | The permission is left out of that comparison | Solved, found by the website test |
| 90 | Half an answer from Gemini could have left checks undone | It is refused, and Qwen does the work | Solved, with a test |
| 91 | In a rare case, Qwen could stay in memory after its last step | It is unloaded after the last step that really used it | Solved, with a test |
| 92 | If Gemini misses a claim, Qwen gives no second opinion any more | Since problem 93, Gemini reads the words a second time. A person still watches the whole video | **Partly solved:** measure it with real videos |
| 93 | First real run: Gemini wrote down "in Chanel today" but forgot Chanel in its list, and nobody was asked | Two small questions about only the words; the answers are joined | Solved on this video, with a test |
| 94 | Google was busy (error 503) in 2 of 15 questions | One more try after 5 seconds. After that, Qwen does that part | Not enough: see 96 |
| 95 | A badly read subtitle, such as "Cusi iewellery", looked like a brand | It is marked "maybe misread", or left out if it was read only once | Solved, with a test |

### Pause, Resume and Stop (29 December 2026)

Asked by the user. The buttons are at the bottom of the progress page.

| Button | What happens |
|---|---|
| **Pause** | The running step is ended and the memory is freed. Finished steps are kept. Other videos can be checked in the meantime |
| **Resume** | Continues. The interrupted step starts again from its beginning. This also works after a restart of the tool |
| **Stop the check** | Asks first, then ends the check without a result. "Run again" starts it from zero |

Code: `api/jobs.py` (new table `controls`), `audit/child.py`, `web/src/components/progress.tsx`.

| # | Problem | Solution | Status |
|---|---|---|---|
| 96 | In the second real run, Google was busy (503) twice within 30 seconds, so Gemini was not used | Up to 5 tries for the video, with waits of 5, 15, 30 and 60 seconds; 3 tries for the questions about the words | Built, with a test. If Google is busy for longer, Qwen does the work |
| 97 | The page then said "a person must check this part", which was wrong | It now says that Google was busy and Qwen does the work | Solved |
| 98 | A step that is stopped in the middle could leave the video at Google | The tool remembers the file and deletes it right after | Solved, with a test |

### Stricter Gemini questions (29 December 2026)

Two Gemini answers that the user made by hand (`brief/`) named weak points. The tool's own answer named none and gave storytelling 5 of 5. Three things were added:

| Added | Result on Tanishq2 |
|---|---|
| Weak points, with the time and what to change | 3 of 3 answers: "Tanishq is first said quite late, at 36 seconds" |
| A separate question: does the video say what to do next? | 3 of 3 answers: no. Storytelling is now "Can be better" |
| Do not write who a person is | 0 names in 3 of 3 answers. Before: 2 names of famous people |

| # | Problem | Solution | Status |
|---|---|---|---|
| 99 | At first, 2 of 3 answers said that the brand was "mentioned" or "appears" late, with a wrong time. Its logo is there from second 0 | Our own tools measure when the brand is first said and first shown, and Gemini gets these times | Solved for Tanishq2, with a test |
| 100 | The question about a clear ending still says yes for a simple last sentence | Left. The new question about the next step catches this | Open |

The time is the start of the sentence (36 s); the word itself comes about 2 seconds later. Gemini finds fewer weak points than the hand-made file (1 instead of 5). These are only ideas and never change the decision.

### Videos where nobody speaks (29 December 2026)

Tanishq1 has only pictures, music and logos. It got 0 of 6 for storytelling, because the six questions are about talking videos. Now the tool first looks at how many words are spoken or shown in full lines (our tools and Gemini). With fewer than 12, it asks four other questions:

| Question for a visual ad | Tanishq1, 3 answers |
|---|---|
| Do the first pictures catch the eye? | Yes, 3 of 3 |
| Is the product easy to see? | Yes, 3 of 3 |
| Is the brand clear? | Yes, 3 of 3 |
| Does it say what to do next? | No, 3 of 3 |

The page says that the video was checked as a visual ad. A story told with text on the screen, and speech that only Gemini hears, still get the six questions. Code: `VISUAL` and `is_visual` in `audit/story.py`.

| # | Problem | Solution | Status |
|---|---|---|---|
| 101 | 0 of 6 for a video without speech | Four questions for a visual ad | Solved for Tanishq1, with a test |
| 102 | The weak points of Tanishq1 differ in each answer. One said that the end screen is shown "very quickly", but it stays about 4 seconds | Left. They are marked as AI's idea and never change the decision | Open |

### Where the storytelling points come from

The team's notes (`updated_ai_influencer_video_audit_questions.md`) name a strong hook, a clear message, storytelling and a call to action. The other points, all exact questions and the four questions for a visual ad are our own choice. They are not an official standard and not a list from MarkGrid or Tanishq. Ask them if they use other points. The questions are in `audit/story.py`.

### All real runs with Gemini (29 December 2026)

| Run | Video | Time | Result |
|---|---|---|---|
| 13:57 | Tanishq2 | 5.6 minutes | Vogue confirmed, Chanel forgotten |
| 15:47 | Tanishq2 | 23.4 minutes | Google was busy, so Qwen did the work |
| 16:18 | Tanishq2 | 6.2 minutes | Chanel and Vogue both found |
| 17:15 | Tanishq2 | 5.4 minutes | Chanel found. **Vogue missed** |
| 17:23 | Tanishq1 | 2.7 minutes | 0 of 6 for storytelling, before the questions for a visual ad |

| # | Problem | Solution | Status |
|---|---|---|---|
| 103 | In the 17:15 run, Gemini named only Tanishq. The second question reads only words, so it cannot find a logo that our reader misread | None yet. Idea: a separate small question about only the logos | **Open** |

### Not tested, or left

- **Few real runs with Gemini's answer.** Cost, limits and accuracy are not known.
- The words from the video and the post caption now also go to Google, with the same tick.
- Test 10 to 15 videos with known answers, and count the mistakes of Gemini and of Qwen.
- We have no own check for text that is hard to read. It comes only from Gemini.
- "Needs a person" stays until someone answers the ad, brand and music questions.

## Documents updated (30 December 2026)

- **Executed:** the tool's `README.md` now has the full setup, with tested download commands for the small model files. `README.md`, `process.md`, `phasing.md`, `architecture_structure.md` and `chart.md` were compared with the code and corrected. No code was changed.
- **Checked:** 259 code tests and 58 website checks passed.
- **Two copies:** six documents are in the main folder and also in `brand-video-audit`: this file, `phasing.md`, `chart.md`, `architecture_structure.md`, `execution.md` and `tool_models.md`. The questions file is there twice too. Only the links differ. Change both copies.
