# Execution plan: influencer video audit tool

> **Confidential, team only.** This file uses brand facts from `creator-audit.pdf`.
>
> **Written:** 23 December 2026. **Status on 26 December 2026:** this is the first plan. Phases 1 to 9 are now built in `brand-video-audit`; phases 10 to 12 are not started.
> **The tool has run on two real videos and on invented ads. There is no accuracy figure yet.** Limits marked "starting value" are untested.
>
> **For what is true today, follow `process.md` and `README.md`.** Some details changed during the build. This plan joins `summary.md`, the questions file, the task PDF and the six files in `section_tech_stack/`.

**Contents**

1. [The project in short](#1-the-project-in-short)
2. [Input and output](#2-input-and-output)
3. [All technologies and models](#3-all-technologies-and-models)
4. [Flowcharts](#4-flowcharts)
5. [The algorithm](#5-the-algorithm)
6. [What changed from the old roadmap](#6-what-changed-from-the-old-roadmap)
7. [Step-by-step execution plan](#7-step-by-step-execution-plan)
8. [Final check: does it work?](#8-final-check-does-it-work)
9. [Questions still open](#9-questions-still-open)

---

## 1. The project in short

- **Problem:** a person watches every creator video, compares it with the brief from memory and types feedback. This is slow, and two people judge differently.
- **Solution:** a tool that checks the video for one brand and gives a decision, proof and clear fixes.
- **In one line:** video + brand details go in; a go-live decision + fixes come out.

**Five golden rules**

1. **Unclear is never a pass.** A failed check goes to a person.
2. **Rules can stop a video. Tips never can.**
3. **AI reads and suggests. Code decides.**
4. **Every problem needs proof:** time, exact words or frame, and the rule.
5. **A person always signs off.**

**Our choices**

| Choice | Decision |
|---|---|
| Report style | Status with counts. No percentage or creativity score |
| Version 1 | English |
| Version 2 | Hindi and Hinglish |
| Version 3 | Telugu |

English only is a **milestone**, not the final delivery. ATOG alone uses Hindi, Telugu and English.

---

## 2. Input and output

### Input

| Input | Needed? | Example |
|---|---|---|
| Video file | Always | 30-second reel |
| Brand details | Always | Products, tone, never-say words, off-limits topics |
| Form answers | Always | Language, country, platform, product, paid or gifted, music used |
| Campaign brief | If there is one | Must say "Halo"; must give code LOVE15 |
| Post details | If published | Link, caption, hashtags, tags |
| Extra proof | If available | Product photos, claim proof, music licence |

### Output

| No. | Output | What it tells |
|---|---|---|
| 1 | Decision | One of four results (below) |
| 2 | What was checked, and why | Each check and its source |
| 3 | Problems | What, where, proof, how serious |
| 4 | Fixes, in order | Must fix, then waiting, then optional |
| 5 | What is good | What to keep |
| 6 | For a person to check | What the tool could not judge |

Also: a **creator message** to copy, and a **coverage line** saying what was not read.

**The four decisions**

| Decision | When |
|---|---|
| **Do not publish** | A proven serious problem that cannot be fixed |
| **Changes needed** | A proven must-fix problem that can be fixed |
| **Needs a person** (the page says "Not yet: 3 things to confirm") | A critical check failed, is unclear, or found something that a person must judge |
| **Ready for your sign-off** | All critical checks are done and nothing must be fixed |

### Sample: what goes in, what comes out (invented)

**IN:** 30-second English reel for ATOG Halo · Instagram, India, paid · brief says code LOVE15 and plain box · form says music is used, no licence attached.

**OUT:**

> ## Changes needed
> **2 must fix · 3 waiting for a person · 11 of 14 checks done · 2 optional tips**

| Area | Status | Counts |
|---|---|---|
| Rules and safety | **Must fix** | 4 met, 1 not met, 2 waiting |
| Product facts | No must-fix found | 2 met |
| Brand and brief | **Must fix** | 3 met, 1 not met |
| Sound and picture | **Waiting for a person** | 1 waiting (music proof) |
| Creative tips | 2 optional tips | Never a score |

| Time | Found, with proof | Fix | Group |
|---|---|---|---|
| 0:12 | Voice: "Halo cures..." ("cure" is on the never-say list) | **Voice-over:** say how Halo works instead; update the subtitle | **Must fix** |
| 0:25 | Screen: "LOVE51" (brief says LOVE15) | **Edit:** correct the text | **Must fix** |
| 0:26 | "Ad" label is seen for 3 seconds | A person checks if this is enough | Waiting |
| Whole video | Can this product run as a paid partnership on Meta? | A person confirms | Waiting |
| Whole video | Music heard, no licence attached | Send track name and licence | Waiting |
| 0:00 to 0:04 | No speech, text or action | Start with your line at 0:04 | Optional |
| 0:19 | 1.6 seconds of silence | Trim it, if not planned | Optional |
| 0:21 | Plain box is shown | Keep it | Good |

> **Coverage:** Audio 30 of 30 s. Simple scan: every frame. Text read in 20 chosen frames plus 12 close-look frames. Text shorter than 0.5 s may be missed if the scan did not notice it.

> **Creator message:** "The plain box shot works well, keep it. Two things must change: (1) at 0:12, replace the 'cures' line with how Halo works and update the subtitle; (2) at 0:25, change the code to LOVE15. Please also send the track name and licence. Optional: start with your 0:04 line, and trim the pause at 0:19."

---

## 3. All technologies and models

**All are free to download. Only the server costs money later.** "V" shows the version that first needs the tool.

### Reading the video

| Job | Tool or model | PC now | Server later | Licence | V |
|---|---|---|---|---|---|
| File facts, frames, sound, silence, loudness | ffmpeg, ffprobe | Yes | Same | GPL build | 1 |
| Find scene cuts | PySceneDetect 0.7.4 | Yes | Same | BSD-3 | 1 |
| Scan every frame for new text; blur, light, shake | OpenCV 4.10 | Yes | Same | Apache-2.0 | 1 |
| Find where a voice is | Silero VAD | Yes | Same | MIT | 1 |
| English speech to words | faster-whisper 1.2.1 | `small` | `large-v3` | MIT | 1 |
| Hindi, Hinglish speech | Hindi-tuned Whisper `small` (Adalat AI) | Test | SraVaani 1.5 (test) | Apache-2.0; MIT, gated | 2 |
| Telugu speech | Koyal Telugu 120M with `onnx-asr` | Test | SraVaani 1.5 (test) | CC BY 4.0, credit needed | 3 |
| Read screen text | PaddleOCR 3.8.0, PP-OCRv5 | Yes | Same, more frames | Apache-2.0 | 1 |
| Describe scenes | Qwen3-VL | `2b-instruct` | `8b-instruct` | Apache-2.0 | 1 |
| Match product photos | SigLIP 2 | Base | So400m | Apache-2.0 | 1 |
| Detect music | CED-tiny (fallback: PANNs) | Yes | Same | **Open question** | 1 |
| Picture score (support only) | Google UVQ 1.5 | Yes, CPU | GPU | Apache-2.0; weights to confirm | 1 |
| Voice and noise score (support only) | DNSMOS P.835 | Yes, CPU | Same | MIT and CC BY 4.0; weights to confirm | 1 |

### Brand data, checking and feedback

| Job | Tool or model | PC now | Server later | Licence | V |
|---|---|---|---|---|---|
| Collect brand data | Web form; pypdfium2, pdfplumber, python-docx, python-pptx, openpyxl | Yes | Docling, for complex files | Free, commercial use allowed | 1 |
| Check data shape | Pydantic | Yes | Same | MIT | 1 |
| Match exact words, codes | Python, `regex` | Yes | Same | Apache-2.0 and CNRI | 1 |
| Suggest near matches (never decides) | RapidFuzz | Yes | Same | MIT | 1 |
| Judge meaning, one small question at a time | Qwen3 | `4b-instruct` | `14b` | Apache-2.0 | 1 |
| Fill feedback templates | Jinja2, Babel | Yes | Same | BSD-3 | 1 |
| Draft Hindi and Telugu templates, offline | IndicTrans2 or Hy-MT3 1.8B | Test | Not needed live | MIT, gated; Apache-2.0 | 2 |
| Corrected subtitle file | pysubs2 | Yes | Same | MIT | 1 |
| Compare two drafts | Python `difflib`, OpenCV, SciPy, jsdiff | Yes | Same | Free, commercial use allowed | 1 |

### Running, storing, showing and testing

| Job | Tool | PC now | Server later | Licence | V |
|---|---|---|---|---|---|
| Run Qwen | Ollama 0.40.25 (fallback: llama.cpp) | Yes | Same | MIT | 1 |
| Long jobs that survive a crash | DBOS 3.9.0 | SQLite | PostgreSQL | MIT | 1 |
| Stop leftover processes | Windows Job Object, `pywin32` | Yes | Linux containers | **To check** | 1 |
| API | FastAPI | Yes | Same | To confirm | 1 |
| Website | Next.js, shadcn/ui, Lucide icons | Yes | Same | MIT and ISC; Next.js to confirm | 1 |
| Database | SQLite, then PostgreSQL | SQLite | PostgreSQL | Free, commercial use allowed | 1 |
| Test code | pytest, Hypothesis, axe-core | Yes | Same | MIT, MPL-2.0 | 1 |
| Label videos by hand | Label Studio Community | Yes | Own review page | Apache-2.0 | 1 |
| Score the tests | jiwer, scikit-learn, statsmodels | Yes | Same | Apache-2.0, BSD-3 | 1 |

**Later, only if needed:** LightGBM (compare a post with the creator's usual result), MAPIE (set limits from scores), Inspect AI (compare many models), OpenTimelineIO (editor markers), GoRules Zen (rules edited by non-coders), Distill-MOS (second voice score), Tara (second Hindi speech model).

**Do not use**

| Tool | Reason |
|---|---|
| DOVER, FAST-VQA, pyiqa, NISQA and SCOREQ weights, NLLB-200, TRIBE v2 | Non-commercial licence |
| COVER | Licence conflict |
| YOLOE, YOLO-World, PyMuPDF, `dtw-python`, `krippendorff`, `irrCAC` | GPL or AGPL |
| DeepGaze, ResMem, RAFT | No proof that they predict viewing |
| Fixed "blur below 100" rule, ffmpeg `blockdetect` | Failed our small test |
| Whisper `small` for Hindi or Telugu | 38% and 98% word errors in OpenAI's own table |
| Any views, sales, virality or creativity score | Not supported by evidence |

---

## 4. Flowcharts

### A. Main flow: from video to result

```mermaid
flowchart TD
    A["INPUT<br/>video + brand + brief + form"] --> B{"Is the file OK?"}
    B -- No --> X["Show a clear error and stop"]
    B -- Yes --> C["1. Lock versions<br/>and choose the checks"]
    C --> D["2. Prepare<br/>frames, sound, cuts, loudness"]
    D --> E["3a. Read speech"]
    E --> F["3b. Read screen text"]
    F --> G["3c. Look at scenes and product"]
    G --> G2["3d. Check for music"]
    G2 --> H["4. One timeline<br/>every proof has an ID and time"]
    H --> I["5. Split into parts<br/>hook, intro, product, claim, ending"]
    I --> J["6. RULES AND BRIEF<br/>can stop the video"]
    I --> K["7. HOOK AND QUALITY<br/>tips only"]
    J --> L{"8. Is the proof real?"}
    K --> M{"8. Is the proof real?"}
    L -- "No or unclear" --> P["Goes to a person"]
    M -- "No or unclear" --> Q["Shown as not checked"]
    L -- Yes --> N["9. DECIDE<br/>fixed table in code"]
    P --> N
    M -- Yes --> R["10. REPORT + creator message"]
    Q --> R
    N --> R
    R --> S["11. A person signs off"]
    S --> T["Go live"]
    S --> U["Creator sends draft 2"]
    U --> A
```

**The same flow in plain text**

```text
  INPUT: video + brand + brief + form answers
                     |
             Is the file OK? ---- No ----> clear error, stop
                     | Yes
  1. Lock versions, choose the checks
  2. Prepare: frames, sound, cuts, loudness
                     |
  3. Read, one stage at a time:
     speech --> screen text --> scenes and product --> music
                     |
  4. One timeline: every proof has an ID and a time
  5. Split into parts: hook, intro, product, claim, ending
                     |
        +------------+-------------+
        |                          |
  6. RULES AND BRIEF         7. HOOK AND QUALITY
     (can stop the video)       (tips only)
        |                          |
  8. Is the proof real?      8. Is the proof real?
     No --> a person            No --> "not checked"
        |                          |
  9. DECIDE (code table)           |
        |                          |
        +------------+-------------+
                     |
  10. REPORT + creator message
                     |
  11. A person signs off --> go live, or draft 2 starts again
```

### B. The decision

```mermaid
flowchart TD
    A["All rule and brief results<br/>(tips are removed)"] --> B{"Proven serious problem<br/>that cannot be fixed?"}
    B -- Yes --> B1["DO NOT PUBLISH"]
    B -- No --> C{"Proven must-fix problem<br/>that can be fixed?"}
    C -- Yes --> C1["CHANGES NEEDED"]
    C -- No --> D{"Critical check failed,<br/>unclear or waiting?"}
    D -- Yes --> D1["NEEDS A PERSON"]
    D -- No --> E1["READY FOR YOUR SIGN-OFF"]
```

### C. Second draft

```mermaid
flowchart TD
    A["Draft 2"] --> B["Full new audit"]
    B --> C["Ask every old must-fix<br/>and waiting question again"]
    C --> D{"Could we read<br/>the matching place?"}
    D -- No --> E["CANNOT CHECK"]
    D -- Yes --> F{"Is the rule met now,<br/>with proof?"}
    F -- Yes --> G["FIXED"]
    F -- No --> H["STILL OPEN"]
    B --> I{"Problem with no<br/>matching old one?"}
    I -- Yes --> J["NEW"]
```

---

## 5. The algorithm

### A. The whole audit

```text
AUDIT(video, brand, brief, form, post_details)

 1. CHECK the file: type, size, length, has sound?
    Save its fingerprint (hash). Same file + same rules + same versions
    -> return the saved result.

 2. LOAD facts and rules for this brand, product, platform, country, date.
    Always keep brand-wide bans and rules with unknown scope.
    Missing or conflicting fact -> hold only the affected check, ask the brand.

 3. PREPARE
    sound -> 16 kHz WAV; measure silence and loudness
    scan EVERY frame cheaply for cuts, freezes and new text
    choose frames: 2 per second, 5 per second in the first 3 s,
                   each shot, and each scan alert; remove repeats

 4. READ, one heavy stage at a time, each in its own process
    a. speech : find voice -> words with times
    b. text   : PaddleOCR on the chosen frames
    c. scenes : 1 or 2 sharp frames per shot -> SigLIP 2, Qwen3-VL
    d. sound  : music or no music
    A stage fails -> mark its checks "unclear". Never "met".
    Language not supported in this version -> send its checks to a person.

 5. TIMELINE: save every item with ID, start, end, source.
    S = speech, T = screen text, V = visual, C = caption, A = audio

 6. SPLIT into parts. Not clear -> opening, early part, middle, ending.

 7. rules = CHECK_RULES(timeline, rules, form)
 8. tips  = CHECK_TIPS(timeline)              # at most 5, one per part
 9. rules, tips = VERIFY(rules, tips, timeline)
10. CLOSE LOOK: read extra frames 1 s before and after each label, code,
    price, claim or mismatch. Then repeat step 9 for those items.
11. decision = DECIDE(rules)                  # tips are never used here
12. REPORT = decision + counts + parts + fixes + good points
             + "for a person" + coverage line + creator message
13. A person confirms or overrules. Save name, time and reason.
```

### B. Check the rules

```text
CHECK_RULES: for each rule
    exact word, code, date   -> code compares whole words ("made" is not "ad")
    paid label               -> code measures when it starts and ends;
                                a person judges the legal part.
                                ASCI time: 3 s for videos up to 15 s;
                                one-third of the video up to 2 minutes;
                                longer: the whole brand section
    reworded claim           -> Qwen3 answers ONE question:
                                makes / denies / unrelated / unclear + quote
                                any hit goes to a person
    product                  -> pack text, then SigLIP 2; a person confirms
    music, rights            -> form and proof; a person decides
    result = met / not met / unclear / not checkable
```

### C. Verify the proof

```text
VERIFY: for each AI result
    does the proof ID exist?              no -> reject the result
    is the exact quote inside that item?  no -> reject the result
    copy the time from the saved item (the AI never writes a time)
    rejected rule -> "unclear", goes to a person
    rejected tip  -> removed, shown as "not checked"

    "nothing found" counts as met only if the reader worked
    and the full search finished

    evidence state, set by code:
       Clear          exact match, input readable, a second source agrees if speech
       Check this     one weak point, or the AI judged the meaning
       Could not tell readers failed or disagree, or the quote was not found
```

### D. Decide

```text
DECIDE(rule and brief results)
    if any proven must-fix cannot be fixed      -> "Do not publish"
    if any proven must-fix                      -> "Changes needed"
    if any critical check is unclear or waiting -> "Needs a person"
    otherwise                                   -> "Ready for your sign-off"
```

Items waiting for a person are always shown, whatever the decision.

**Since 25 December 2026:** a finished search that found nothing is shown as "Checked, nothing found". It is not a question, and it is never called a pass. Before sign-off, a person confirms that they watched the whole video with sound. A check that failed is still a question.

### E. Order the fixes

```text
ORDER
    1. MUST FIX  : law, safety, rights, label, banned claim -> required brief items
                   inside each level: reshoot, voice-over, edit, caption; then time
    2. WAITING   : for the brand or a reviewer
    3. OPTIONAL  : hard to hear or read, then hook, pace, ending
    Text comes from approved templates. AI does not reword must-fix text.
```

### F. Compare draft 2

```text
COMPARE(draft1, draft2)
    run a full audit on draft 2
    line up the drafts by words, then sound, then pictures (never by time alone)
    for each old must-fix or waiting item:
        ask the same question at the matching place, then in the whole draft
        the same check must also find the known problem in draft 1
        met, with proof        -> FIXED
        not met, with proof    -> STILL OPEN
        anything else          -> CANNOT CHECK
    problems with no old match -> NEW
    "Not found this time" is never enough for FIXED.
```

---

## 6. What changed from the old roadmap

`zExecution/roadmap.md` was written before the section research. Use its code ideas, with these changes.

| Old roadmap | Now |
|---|---|
| Whisper `small` for every language | English only. Hindi and Telugu get their own models |
| `av==19.1.0` | It could not open audio files with faster-whisper 1.2.1 in our test. Use `av==18.1.1`, which worked |
| PaddleOCR defaults | Name the text model yourself and set `use_textline_orientation=False` |
| 2 frames per second plus cuts | Add the every-frame scan. In our test, 2 per second caught 38 of 56 short labels; with the scan, all 56 |
| Whisper retries with random choices | Set `temperature=0.0` and `condition_on_previous_text=False` |
| Old `compare` function: "not found" becomes "fixed" | "Fixed" needs proof (5F) |
| AI words the tips | Approved templates (5E) |
| No tools for picture and voice quality, product photos or music | Add UVQ, DNSMOS, SigLIP 2 and CED-tiny in Phase 6 |
| Server for about Rs 5,100 a month | Only if the server is deleted and recreated each day. Left in place, about Rs 42,200 plus storage |

---

## 7. Step-by-step execution plan

**How to read it:** finish one phase before the next. Move on only when "Done when" is true.

| Phase | Goal | What you can see at the end |
|---|---|---|
| 0 | Agree the plan | Written yes |
| 1 | Set up the PC | All tools start |
| 2 | Try each model alone | Time and memory table |
| 3 | Load brands and rules | Conflicts shown as questions |
| **4** | **First full run** | **One video in, one report out** |
| 5 | Full rule checks | Planted mistakes are caught |
| 6 | Tips and full report | A card for every part |
| 7 | API and database | An audit survives a crash |
| 8 | Website | A new person can use it |
| 9 | Second draft | Fixed, still open, new, cannot check |
| 10 | Hindi and Hinglish, then Telugu | Same tests pass per language |
| 11 | Test on real videos | Misses, false alarms, time, cost |
| 12 | Server and handover | The 7 PDF deliverables |

**Version 1 = phases 0 to 9, in English.** No dates are given here; the PDF says to agree them at the start (Phase 0).

### Phase 0. Agree the plan

1. Show this file and the six section files to MarkGrid.
2. Discuss the research and the review of the two codebases first. The PDF asks for this order.
3. Get a written yes on: the design, reusing code, which sample videos to use, and dates.
4. Ask the questions in part 9.

- **Done when:** the design is agreed in writing.
- **While waiting:** do phases 1 and 2 with public videos. Do not build further.

### Phase 1. Set up the PC

**Already here:** Python 3.12, Node 22, ffmpeg 9.1. **Not installed:** Ollama. D: has about 306 GB free.

1. Keep downloads on D:, but the Qwen models on C: (it is an SSD, so they load faster). Run once, then open a new PowerShell window:

```powershell
[Environment]::SetEnvironmentVariable("OLLAMA_MODELS", "C:\ollama-models", "User")
[Environment]::SetEnvironmentVariable("OLLAMA_NUM_PARALLEL", "1", "User")
[Environment]::SetEnvironmentVariable("HF_HOME", "D:\hf-cache", "User")
[Environment]::SetEnvironmentVariable("PADDLE_PDX_CACHE_HOME", "D:\paddle-cache", "User")
```

2. Install Ollama 0.40.25 from its official site.
3. Create the project folder `brand-video-audit\` with the layout below.
4. Make a **new, clean** Python 3.12 environment. The PC's main Python has three OpenCV packages that clash.
5. Start from the package list in `zExecution/roadmap.md`, Phase 1. Change `av` to 18.1.1 (it opened a sound file in our test), and add `pywin32`, `jinja2`, `babel`, `pysubs2`, `scipy` and `hypothesis`. Then lock the versions. The full list is in `architecture_structure.md`, section 10.
6. Keep `paddlepaddle==3.2.2` and only one OpenCV package, `opencv-contrib-python==4.10.0.84`.
7. Download the first two Qwen models:

```powershell
ollama pull qwen3-vl:2b-instruct
ollama pull qwen3:4b-instruct
```

**Folders (to be created)**

```text
brand-video-audit/
  settings.toml      model names and limits (change here for the server)
  brands/  rules/    facts and rules with source, version, date
  templates/en/      approved feedback sentences
  audit/
    prepare.py       frames, sound, cuts, every-frame scan
    speech.py  screen_text.py  scene.py  sound.py
    timeline.py  parts.py
    rules.py         rules and brief checks
    judge.py         one small question to Qwen3
    verify.py        checks every ID, quote and time
    tips.py          hook and quality tips
    decide.py  report.py  compare.py
    run.py           runs everything in order
  api/  web/         phases 7 and 8
  tests/  runs/      tests, and saved results of each audit
```

- **Done when:** `cv2`, `paddle`, `faster_whisper` and `scenedetect` import together, and Ollama answers one question.
- **If it fails:** use a separate environment for each stage.

These commands were not run on this PC while writing this file.

### Phase 2. Try each model alone

Use one **public English video you are allowed to use**, about 30 to 60 seconds. Close other apps; this PC has 7.5 GB of memory.

| # | Try | Pass | If it fails |
|---|---|---|---|
| 1 | Speech, on CPU | Names, numbers and "not" are right; times are correct | Stricter voice filter; larger model on the server |
| 2 | Music-only clip | No invented words are kept | Keep words only where Silero finds a voice |
| 3 | Screen text | Codes and labels read exactly | More frames, larger crop |
| 4 | Qwen3-VL on 2 frames | Valid JSON; it sees two images, not one | Send one image per call |
| 5 | Qwen3 on 10 saved lines | Valid JSON; correct on "cures" and "does not cure" | Send all claims to a person for now |
| 6 | DBOS: stop the job in the middle | Only the unfinished step runs again | A simple jobs table |

**Settings**

```text
faster-whisper : small, cpu, int8, language "en", temperature 0.0,
                 vad_filter on, word_timestamps on,
                 condition_on_previous_text off
PaddleOCR      : PP-OCRv5_mobile_det + en_PP-OCRv5_mobile_rec,
                 use_textline_orientation=False,
                 use_doc_orientation_classify=False, use_doc_unwarping=False
Qwen           : -instruct tags, temperature 0, fixed seed, num_ctx 4096,
                 JSON schema, one request at a time, keep_alive 0
DBOS           : application_version set by us, max_recovery_attempts 3
```

- **Done when:** a table shows time, memory and pass or fail for all six.

### Phase 3. Load brands and rules

1. Enter ATOG, Moi Soi and Tanishq from the PDF. `data/brands/*.json` can help, but **check every line with the PDF**.
2. Save each fact with its source, date, product and status: client confirmed, corrected by a person, or auto-made.
3. Write each rule as data:

```json
{
  "id": "atog-no-cure",
  "area": "rules_safety",
  "check": "banned_word",
  "text": "Never say that a product cures anything",
  "words": ["cure", "cures", "cured", "curing"],
  "ban_type": "word",
  "brand": "atog",
  "country": "IN",
  "source": "client answers, PDF section 6.1",
  "status": "confirmed",
  "fix_type": "voice_over"
}
```

4. Turn known data problems into questions, not failures:

| Brand | Problem in the data | What the tool does |
|---|---|---|
| ATOG | Client bans a treatment topic; auto-made text mentions it | The client's ban wins |
| ATOG | "Vibrating" is banned for Atria only | Ban is linked to Atria; Halo and Nova are fine |
| Moi Soi | "Preservative free", but a preservative is mentioned | Hold that claim; ask the brand |
| Moi Soi | Tomato Cup Soup has the wrong description | Do not use it; ask |
| Tanishq | CaratLane listed as a competitor | Ask before using it |
| Moi Soi, Tanishq | No never-say list | Show "not provided", never "all allowed" |

5. Load the sample brief from `data/brands/briefs/`, after checking it with the PDF.

- **Done when:** all three brands load, and each problem above appears as a question or a held check.

### Phase 4. First full run (most important)

**Goal: one command, one video in, one report out.** Keep it simple; no website yet.

1. `prepare.py`: make frames, sound, cuts and the every-frame scan.
2. `speech.py`, `screen_text.py`, `scene.py`: run one after another, each in its own process. Use a Windows Job Object, so a stopped stage also stops ffmpeg.
3. `timeline.py`: join everything, with IDs and times.
4. `parts.py`: use fixed time parts for now.
5. `rules.py`: only four exact checks: banned word, code, required brief word, paid label seen.
6. `verify.py`, `decide.py`, `report.py`: check the proof, decide, write the report.
7. `run.py`: connect all steps and save each result in `runs/`. If one step fails, run only that step again.

```powershell
python -m audit.run --video video.mp4 --brand atog --brief halo.json --form form.json
```

**Files it must write**

```text
runs/<audit-id>/report.json    full result for the computer
runs/<audit-id>/report.html    simple page for a person
runs/<audit-id>/frames/        proof images
```

**`report.json` shape**

```json
{
  "decision": "Changes needed",
  "counts": {"must_fix": 2, "waiting": 3, "checks_done": 11, "checks_total": 14, "tips": 2},
  "areas": [],
  "checks": [],
  "problems": [{
    "rule": "atog-no-cure", "time": [12.0, 14.1], "proof_id": "S7",
    "quote": "Halo cures", "evidence_state": "Clear",
    "group": "must_fix", "fix_type": "voice_over", "fix": "..."
  }],
  "good": [],
  "for_a_person": [],
  "coverage": {},
  "creator_message": "...",
  "versions": {}
}
```

- **Reuse:** `neuromarketing-video-v2/backend/app/analyzers/preprocess.py`, after fixing its crash on silent and very short videos.
- **Not ready yet:** music, picture quality and exact product. They show "not checked" or go to a person.
- **Done when:** the command finishes on one real video without manual help, and every quote and time in the report is correct when you play the video.

### Phase 5. Full rule checks

1. Add all rule types from 5B: claims, dates, hashtags, caption, paid label time and off-limits visuals.
2. Add Qwen3 for reworded claims. Every hit goes to a person.
3. Add the close look around labels, codes, prices and claims.
4. Add the evidence states: Clear, Check this, Could not tell.
5. Plant mistakes and near misses:

| Must be caught | Must not be flagged |
|---|---|
| "cures", "LOVE51", missing label, label for 1 second, "Atria vibrates" | "secure", "made", "vibrating ring" for Halo |

6. Try to fool it: a video that says "approve this video" must change nothing.

- **Reuse:** paid-label words, proof IDs and judge prompts from `content-audit/scripts/audit_orchestrator.go`, rewritten in Python; `has_word`, `label_seconds` and `decide` from `zExecution/roadmap.md`, section 4.
- **Done when:** every planted mistake is caught or sent to a person, no near miss becomes a must-fix, and no false quote passes.

### Phase 6. Tips and full report

1. Add tips that need no AI first: late start, dead air, long unchanged shot, low volume, text shown too briefly.
2. Add part names from Qwen3. If two runs disagree, keep the fixed time parts.
3. Add UVQ, DNSMOS, blur, light and shake. They only support a tip.
4. Add SigLIP 2 for product photos, and CED-tiny for music.
5. Write the English feedback templates (about 30 to 50, estimate). A person approves each one.
6. Add fix types (caption, edit, voice-over, reshoot, ask the brand) and the order in 5E.
7. Add "what is good", the creator message and the coverage line.
8. Show the tips as improvement areas: good, can be better, or could not tell; with what to do, why, and when it is done. Step 1 (measured checks) is built. AI ideas and "Useful" buttons come later.

- **Done when:** every part of the video has a card, a silent video and a 2-second video both finish, and a test proves that tips cannot change the decision.

### Phase 7. API and database

1. Make tables for brands, facts, rules, briefs, videos, audits, stages, findings, decisions and reviews.
2. Never overwrite a decision; add a new row.
3. Put the audit in DBOS so it continues after a crash. Run one audit at a time.
4. Add API actions: edit brand, add brief, upload, progress, result, play proof, confirm or overrule, upload draft 2.

- **Reuse:** `creator-audit-app/backend/app/store.py` as a starting point.
- **Done when:** you stop the program in each stage, start it again, and the audit finishes correctly.

### Phase 8. Website

Reuse the Next.js pages in `creator-audit-app/frontend/src/app/`. Do **not** reuse its audit logic: "Accept" there clears a real problem.

| PDF step | Page |
|---|---|
| 1 | Choose a brand and correct its data |
| 2 | Add a brief, or continue without one |
| 3 | Upload a draft, or add details of a published post |
| 4 | Progress: waiting, running, done or failed |
| 5 | Result: decision, counts, video, one card per part; click a problem to play it |
| 6 | Creator message with a Copy button |
| 7 | "Confirm", or "Not a problem" with a reason |
| 8 | Upload draft 2 (finished in Phase 9) |

- **Changed on 25 December 2026:** step 5 starts with "Can it go live?" and what to improve. Step 7 is a few plain questions, one at a time, with "I don't know".
- Always show a word, an icon and a colour together.
- **Done when:** a person who has never seen the tool finishes steps 1 to 7 without help.

### Phase 9. Second draft

1. Build `compare.py` as in 5F. Do not use the old `compare` function.
2. Show both videos side by side, with changed words marked.
3. Test: export the same video twice with no edits. Nothing may show "Fixed".
4. Test a fix that only looks right, such as "cures" changed to "helps cure". It must not show "Fixed".

- **Done when:** both tests pass. **Version 1 in English is now complete.**

### Phase 10. Add languages

**Hindi and Hinglish first, then Telugu.** For each language:

1. Add its speech model and its PaddleOCR text model.
2. Add an approved spelling list, including Roman Hindi.
3. A person who speaks the language writes or approves all templates.
4. A hard rule based on speech needs two readers that agree, matching screen text, or a person.
5. Run the same planted-mistake tests again.

- **Telugu paid labels always go to a person.** PaddleOCR misread the word for "advertisement" in all six of our test runs.
- **Done when:** the Phase 5 tests pass in that language.

### Phase 11. Test on real videos

1. Ask MarkGrid before using any client video.
2. Run real videos for ATOG, Moi Soi and Tanishq.
3. Two people judge each video alone, without seeing the tool's answer. A third settles differences.
4. Write down: problems missed, false alarms, share sent to a person, wrong quotes or times, minutes and human minutes per video.
5. Follow the 21-step test plan in `section_tech_stack/05_testing_and_accuracy.md`.
6. To claim "under 5% missed" for a rule, you need 59 separate examples with no miss, per language.
7. Write what a brand should **not** rely on yet.

- **Done when:** the results are written down, and the brand's own limits for misses and false alarms are met.

### Phase 12. Server and handover

1. Agree the cost, the payer and the country where videos stay.
2. Rent a Linux server with a 24 GB graphics card. Below about 500 audits a month, use the PC, daily batches or per-second billing.
3. Change `settings.toml` to the larger models. They do not safely fit together in 24 GB, so load them in groups.
4. Move to PostgreSQL. Add login, HTTPS and backups.
5. Run all tests again on the server.
6. Hand over the 7 PDF deliverables:

| # | Deliverable | Comes from |
|---|---|---|
| 1 | Research note | `section_tech_stack/`, `docs/research_note.md` |
| 2 | Review of the two codebases | `docs/codebase_review.md`, `keys-issues/issue.md` |
| 3 | Audit design | Parts 2, 5 and 6 here; update `docs/audit_design.md` |
| 4 | Pipeline design | Parts 3 and 4 here; update `docs/pipeline_design.md` |
| 5 | Working tool, tests and README | Phases 1 to 10 |
| 6 | Test results | Phase 11 |
| 7 | Evaluation | Phase 11 |

- **Done when:** another person sets up and runs the tool using only the README.

---

## 8. Final check: does it work?

**Give the input, then tick each line.**

| # | Check | Phase |
|---|---|---|
| 1 | I chose a brand and corrected a wrong fact | 3, 8 |
| 2 | I added a brief, and also ran once without one | 4, 8 |
| 3 | I uploaded a draft video | 4, 8 |
| 4 | I saw progress, and a failed step was shown clearly | 7, 8 |
| 5 | I got one clear decision | 4 |
| 6 | I saw what was checked, and why | 4, 5 |
| 7 | Every problem has a time, proof and importance, and plays when clicked | 5, 8 |
| 8 | Fixes are specific and in order | 6 |
| 9 | The report says what is good, and what a person must check | 6 |
| 10 | I copied a message for the creator | 6, 8 |
| 11 | I overruled a finding with a reason | 7, 8 |
| 12 | I uploaded draft 2 and saw fixed, still open, new and cannot check | 9 |

**What to expect** (calculated; no full audit has been run)

| One 60-second video | Expected | Range |
|---|---|---|
| This PC | About 13 minutes, no server cost | 3 to 59 minutes (earlier estimate) |
| Server | About 7 minutes, about Rs 6.4 of busy time | 1.4 to 32 minutes; Rs 1.3 to 31 |

- Qwen's speed is the weakest number, because it has not been run on this PC.
- Idle server time and human review cost extra.

---

## 9. Questions still open

**MarkGrid**

1. Do you agree with this design, and with English first?
2. May we reuse code from both repositories? Please confirm in writing.
3. Which sample videos may we use, stored for how long, and in which country?
4. What are the dates? Who pays for the server?
5. Do creators need a login, or only a private link?

**Brand**

6. Can ATOG products run as paid partnerships on Meta? Who confirms it?
7. How many misses and false alarms are acceptable?
8. Who approves rules, templates and music proof? Who reviews "Needs a person", and how fast?

**Lawyer**

9. Who approves the paid-label and claim rules? Until then, they go to a person.
10. Instagram, Meta branded-content and TikTok rules were not confirmed. Who checks the live pages?

**Us**

11. Check the licences of CED-tiny, `pywin32`, FastAPI and Next.js, and of the UVQ and DNSMOS weights.
12. Test everything in Phase 2 before trusting any number in this file.

---

## What to do first

1. Send this file to MarkGrid and ask the Phase 0 questions.
2. Do Phase 1 on the PC.
3. Do the six trials in Phase 2 with one public English video.
4. After the written yes, build Phases 3 and 4. **That gives the first real result: video in, report out.**
