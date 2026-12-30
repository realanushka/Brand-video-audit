# Tools and models: what, why, how they help, best alternative

> **Source:** `execution.md` (part 3) and `section_tech_stack/`. **Written:** 24 December 2026. **Updated:** 29 December 2026 (Gemini is the main viewer, Qwen is the backup).
>
> **Alternatives:** those marked **(R)** come from our research files. The others are general suggestions: **we have not tested them, and their licences must be checked before use.**

**Status, checked against the code on 27 December 2026**

| Mark | Meaning | Tools and models |
|---|---|---|
| ✅ Used now | The tool uses it today | 30 entries. Qwen3-VL and Qwen3 are the **backup** |
| ⏳ Planned | For a later phase; no code uses it yet | Hindi-tuned Whisper, Koyal Telugu, SraVaani 1.5, Babel, IndicTrans2, PostgreSQL, Label Studio, jiwer, scikit-learn, statsmodels |
| ❌ Not used | Only an idea from the first plan | Google UVQ 1.5, Hypothesis, axe-core |

**How to read each entry**

- **Status:** used now, planned or not used.
- **What:** what the tool or model is.
- **Why:** why we chose it.
- **Helps:** what it does in our project.
- **Alternative:** the best replacement if it fails.

**Tool or model?** A **tool** is a program that follows fixed steps. A **model** is a trained AI that reads, listens, looks or judges.

**Contents**

- [Quick answer: our tool or the alternative?](#quick-answer-our-tool-or-the-alternative)

1. [Read the video](#1-read-the-video)
2. [Brand data and rule checks](#2-brand-data-and-rule-checks)
3. [Feedback and second draft](#3-feedback-and-second-draft)
4. [Run, store and show](#4-run-store-and-show)
5. [Test the tool](#5-test-the-tool)
6. [Later, only if needed](#6-later-only-if-needed)
7. [Do not use](#7-do-not-use)

---

## Quick answer: our tool or the alternative?

**Best pick = our recommendation for this project today.** It is based on our research, PC limits and licences, not on accuracy tests with real ads. In Phase 2 we tried our own models, but not the alternatives.

**The last column** says why we did not pick the alternative. Where the best pick is "both", it says why one alone is not enough. For music, the best pick is the alternative itself, so it explains that choice.

| Job | Our tool | Used now? | Best alternative | Best pick, in one line | Why the alternative is not better here |
|---|---|---|---|---|---|
| Open and cut video | ffmpeg | ✅ Used now | PyAV | **ffmpeg:** does frames, sound, silence and loudness in one tool | Needs more of our own code for the same work |
| Find shot changes | PySceneDetect | ✅ Used now | TransNetV2 | **PySceneDetect:** simple and light; switch only if it misses soft fades | An extra AI model to load on a PC with little memory |
| Scan frames | OpenCV | ✅ Used now | scikit-image | **OpenCV:** fast enough to scan every frame | Usually slower, and we scan every frame |
| Find voice | Silero VAD | ✅ Used now | pyannote.audio | **Silero VAD:** small, and we do not need to separate speakers | Heavier, and its main strength (separating speakers) is not needed |
| English speech | faster-whisper | ✅ Used now | whisper.cpp | **faster-whisper:** easy to use from Python, with word times | Uses the same Whisper models, so no clear accuracy gain for us |
| Hindi speech, PC | Hindi-tuned Whisper `small` | ⏳ Planned | IndicConformer | **Hindi-tuned Whisper:** small enough to try on our PC; must pass our test | Bigger (600M), and you must accept terms before download |
| Telugu speech, PC | Koyal Telugu 120M | ⏳ Planned | IndicConformer | **Koyal:** small and made for Telugu; must pass our test | Bigger (600M), and you must accept terms before download |
| Indian speech, server | SraVaani 1.5 | ⏳ Planned | IndicConformer | **SraVaani 1.5:** gives word times; must pass our test | We have not confirmed that it gives word times, which our proof needs |
| Read screen text | PaddleOCR | ✅ Used now | RapidOCR | **PaddleOCR:** already set up and tried in our small tests | Can run the same PP-OCR models, so we expect no clear accuracy gain |
| **Watch the whole video:** pictures, claims, other brands, parts, story | Gemini 3.5 Flash-Lite | ✅ Used now, **main**. Needs a key and a tick for each video | Qwen, our backup | **Gemini:** watches the video with sound, needs no graphics card, and took 5.4 to 6.2 minutes instead of 18.3 (one video, three runs) | Slower, and weaker in our tests. But it is free and private, so it stays as the backup |
| Describe scenes | Qwen3-VL | ✅ Used now, as the backup | InternVL | **Qwen3-VL:** has a small `2b` size and runs in Ollama | No clear gain found, and we would have to redo our setup and tests |
| Match products | SigLIP 2 | ✅ Used now, if there are brand photos | OpenCLIP | **SigLIP 2:** newer model with a clear licence | Many versions to choose from, and each licence needs its own check |
| Detect music | CED-tiny | ✅ Used now | PANNs | **PANNs, unless CED-tiny's licence is cleared;** CED-tiny is smaller | PANNs is larger, but that is a smaller problem than an unclear licence |
| Picture quality | **OpenCV checks** (built, in the improvement areas) | ✅ Used now | UVQ 1.5, not installed | **Both, later:** UVQ misses dark and shaky video. OpenCV measures blur and light today | UVQ needs PyTorch, and it gives a score, which we do not show |
| Voice quality | DNSMOS | ✅ Used now | Distill-MOS | **DNSMOS:** tiny and quick in our small test | No proven gain for us yet; kept as a later second opinion |
| Read brand files | pypdfium2 and the other readers | ✅ Used now | Docling | **Our readers:** light for the PC; Docling only for complex files | Heavier than we need for simple files on a small PC |
| Check data shape | Pydantic | ✅ Used now | `jsonschema` | **Pydantic:** works directly with FastAPI | Only checks JSON; it does not give us ready Python objects |
| Exact words | `regex` | ✅ Used now | Python `re` | **`regex`:** better for Hindi and Telugu letters | Weaker support for Hindi and Telugu letters |
| Near matches | RapidFuzz | ✅ Used now | `difflib` | **RapidFuzz:** faster, and made for this job | Slower, and has fewer ways to compare words |
| Judge meaning | Qwen3 | ✅ Used now, as the backup | Gemma | **Qwen3:** clear Apache-2.0 licence and a small `4b` size | Its terms need a review first, and we found no proven gain |
| Feedback text | Jinja2 | ✅ Used now | `string.Template` | **Jinja2:** supports conditions and lists | Cannot do conditions or lists, which our reports need |
| Language rules | Babel | ⏳ Planned | Project Fluent | **Babel:** works well with Jinja2 | Uses a new file format to learn, with no big gain for three languages |
| Draft translations | IndicTrans2 or Hy-MT3 | ⏳ Planned | Human translator | **Both:** the model drafts, a person approves | A person alone is the safest, but slower when starting from zero |
| Storytelling and audience fit | Gemini 3.5 Flash-Lite | ✅ Used now | Qwen3 4B, our backup | **Gemini:** it watches the video, not only the words | It reads only the words. In our first comparison, Gemini may have been too generous (5 of 5; Qwen: 3 of 5). Since then it gets a stricter question about the next step, and other questions for a video without speech |
| Subtitle file | pysubs2 | ✅ Used now | `srt` | **pysubs2:** supports more subtitle formats | Works with SRT files only |
| Compare words | `difflib` | ✅ Used now | diff-match-patch | **`difflib`:** already in Python | One more package, and it compares letters rather than words by default |
| Find the same sound in two drafts | SciPy | ✅ Used now | Our own code | **SciPy:** ready-made and fast | More code to write and test, with more chance of mistakes |
| Show changed words | jsdiff | ✅ Used now | diff-match-patch | **jsdiff:** can compare word by word | Compares letters by default, so word changes need extra work |
| Run AI models | Ollama | ✅ Used now | llama.cpp | **Ollama:** easiest setup; use llama.cpp if answers keep changing | More manual setup of models and settings |
| Survive crashes | DBOS | ✅ Used now | Simple jobs table | **DBOS:** crash recovery is built in | We would have to write and test the restart logic ourselves |
| Stop leftover programs | Job Object, `pywin32` | ✅ Used now | `psutil` | **Job Object:** Windows closes the whole group together | Must find each program itself, so it can miss one |
| API | FastAPI | ✅ Used now | Django Ninja | **FastAPI:** light, and fits our Python code | Brings in all of Django, which is more than we need |
| Website | Next.js | ✅ Used now | Vite with React | **Next.js:** we can reuse our existing pages | We would have to move our existing Next.js pages |
| Page design | Tailwind CSS, Lucide | ✅ Used now | shadcn/ui | **Tailwind CSS with our own small parts:** enough for a small website | More ready-made parts than we need now. It can be added later |
| Database | SQLite, then PostgreSQL | ✅ SQLite, ⏳ PostgreSQL | PostgreSQL from day one | **SQLite on the PC, PostgreSQL on the server** | Extra setup on the PC, with no gain while one person uses it |
| Code tests | pytest | ✅ Used now | `unittest` | **pytest:** shorter tests | Needs more code for the same test |
| Odd inputs | Hypothesis | ❌ Not used | Hand-written cases | **Hand-written cases for now:** they cover the known mistakes. Hypothesis can be added later to find surprises | They cover only what we think of |
| Website access check | axe-core | ❌ Not used | Lighthouse | **axe-core:** easy to add to automatic tests | Uses axe-core for its access checks, and adds speed checks we do not need here |
| Label videos | Label Studio | ⏳ Planned | CVAT | **Label Studio:** no Docker needed; block its network first | Needs WSL2 and Docker on Windows, which is heavy for our PC |
| Speech errors | jiwer | ⏳ Planned | `evaluate` | **jiwer:** small and made for this | A larger package that uses jiwer for this score anyway |
| Test scores | scikit-learn | ⏳ Planned | TorchMetrics | **scikit-learn:** has all we need without PyTorch | Needs PyTorch, a large install, for simple counts |
| Likely ranges | statsmodels | ⏳ Planned | SciPy | **statsmodels:** simple functions for ranges | Can do it too, but covers fewer of the statistics we may need |

**Only one change to consider now:** use PANNs instead of CED-tiny if its licence is not cleared.

---

## 1. Read the video

### Prepare the file

**ffmpeg and ffprobe** (tool)
- **Status:** ✅ Used now
- **What:** programs that open, cut, convert and measure video and sound.
- **Why:** free, and handle almost every video format.
- **Helps:** get frames, sound, video length, silence and loudness.
- **Alternative:** PyAV (uses the same ffmpeg libraries from Python).

**PySceneDetect** (tool)
- **Status:** ✅ Used now
- **What:** finds where one shot changes to the next.
- **Why:** simple, runs on our PC, BSD-3 licence.
- **Helps:** splits the video into shots, so we look at every shot.
- **Alternative:** TransNetV2 (an AI model; may do better on soft fades).

**OpenCV** (tool)
- **Status:** ✅ Used now
- **What:** a library for working with images.
- **Why:** fast enough to scan every frame without AI.
- **Helps:** notices new text on screen, and measures blur and light for the improvement areas. Shake is not measured yet.
- **Alternative:** scikit-image (easier for some tasks, usually slower).

### Listen to speech

**Silero VAD** (model)
- **Status:** ✅ Used now (inside faster-whisper)
- **What:** finds where a person is speaking. VAD means "voice activity detection".
- **Why:** very small, runs on CPU, MIT licence.
- **Helps:** stops the speech model from inventing words during music or silence.
- **Alternative:** pyannote.audio (heavier; can also separate speakers).

**faster-whisper** (tool that runs the Whisper model)
- **Status:** ✅ Used now (`small`, English). `large-v3` is for the server
- **What:** turns speech into words with times.
- **Why:** a faster version of OpenAI's Whisper that also runs on CPU.
- **Helps:** finds banned words, claims and codes in English speech. `small` on the PC, `large-v3` on the server.
- **Alternative:** whisper.cpp (same models, light on memory).

**Hindi-tuned Whisper `small`, Adalat AI** (model) · Version 2
- **Status:** ⏳ Planned, Phase 10
- **What:** Whisper trained further on Hindi.
- **Why:** normal Whisper `small` has about 38% word errors in Hindi.
- **Helps:** reads Hindi and Hinglish speech on our PC.
- **Alternative:** SraVaani 1.5, Tara or IndicConformer **(R)**.

**Koyal Telugu 120M with `onnx-asr`** (model + the tool that runs it) · Version 3
- **Status:** ⏳ Planned, Phase 10
- **What:** a small speech model made for Telugu.
- **Why:** normal Whisper `small` has about 98% word errors in Telugu.
- **Helps:** reads Telugu speech on our PC. We must give credit (CC BY 4.0).
- **Alternative:** SraVaani 1.5 or IndicConformer **(R)**.

**SraVaani 1.5** (model) · Server, versions 2 and 3
- **Status:** ⏳ Planned, for the server
- **What:** a speech model for Indian languages.
- **Why:** one model for Hindi and Telugu, and it gives word times.
- **Helps:** planned as the stronger speech reader on the server, after testing.
- **Alternative:** IndicConformer 600M **(R)**; Tara for Hindi **(R)**.

### Read and understand the picture

**PaddleOCR (PP-OCRv5)** (tool + models)
- **Status:** ✅ Used now (English)
- **What:** reads text inside images. OCR means "optical character recognition".
- **Why:** free, runs on CPU, and has models for our languages.
- **Helps:** reads codes, subtitles, prices and "Ad" labels on screen.
- **Alternative:** RapidOCR (lighter way to run the same models); EasyOCR.

**Gemini 3.5 Flash-Lite** (model, at Google) · main viewer since 29 December 2026
- **Status:** ✅ Used now, if a key is saved and the box is ticked for the video. 4 real runs on 2 videos
- **What:** watches a whole video with sound and answers questions about it.
- **Why:** faster than Qwen on our PC, and it needs no graphics card, which helps on a server.
- **Helps:** pictures, claims, other brands, parts, story, audience, and weak points with the time. Two small questions about only the words catch a brand that it forgot.
- **Weak points:** the video goes to Google, it can cost money, its answers can change, and it can forget something (Chanel in the first run, the Vogue logo in the newest). Google can also be busy: then the tool tries up to 5 times, and Qwen takes over.
- **Alternative:** Qwen on this PC (our backup), or a bigger Gemini model **(not tested)**.

**Qwen3-VL** (model)
- **Status:** ✅ Used now, as the backup for Gemini (`2b-instruct`)
- **What:** looks at images and answers questions about them. VL means "vision-language".
- **Why:** open, Apache-2.0, and its `2b` size is meant for our small PC.
- **Helps:** describes scenes, actions and products. `2b-instruct` on the PC, `8b-instruct` on the server.
- **Alternative:** InternVL (another open image-and-text model family).

**SigLIP 2** (model)
- **Status:** ✅ Used now, but only when the brand gives photos. Not tested with real brand photos
- **What:** measures how closely an image matches another image or a text.
- **Why:** quicker and more direct for matching than a chat model.
- **Helps:** compares video frames with the brand's product photos. A person confirms.
- **Alternative:** OpenCLIP (same idea, many model sizes).

### Check sound and quality

**CED-tiny** (model)
- **Status:** ✅ Used now
- **What:** recognises types of sound, such as music or speech.
- **Why:** tiny and runs on CPU. **Its licence is still an open question.**
- **Helps:** detects music, so we can ask for the licence. It does not name the song.
- **Alternative:** PANNs **(R)**; its licence is clearer.

**Google UVQ 1.5** (model)
- **Status:** ❌ Not used. Not installed; optional later
- **What:** scores picture quality without needing the original video.
- **Why:** the common alternatives we checked are non-commercial.
- **Helps:** would support a tip about a blurry or compressed picture. Never decides. **Not installed yet.**
- **Alternative:** OpenCV checks for blur, light and shake, plus a person.

**DNSMOS P.835** (model)
- **Status:** ✅ Used now, only when no music plays
- **What:** scores voice clarity and background noise.
- **Why:** only 1.2 MB, and took about 1 second in our small test.
- **Helps:** supports a tip such as "the voice is hard to hear". Never decides.
- **Alternative:** Distill-MOS **(R)**.

---

## 2. Brand data and rule checks

**Document readers: pypdfium2, pdfplumber, python-docx, python-pptx, openpyxl** (tools)
- **Status:** ✅ Used now, only when you upload a brand document. pypdfium2 works in the background for pdfplumber and PaddleOCR
- **What:** read PDF, PDF tables, Word, PowerPoint and Excel files, in that order.
- **Why:** light, free, and need no AI.
- **Helps:** bring brand details and briefs into the tool.
- **Alternative:** Docling **(R)**, for complex files on the server.

**Pydantic** (tool)
- **Status:** ✅ Used now
- **What:** checks that data has the right fields and types.
- **Why:** catches wrong or missing data early.
- **Helps:** checks brand facts, rules and the AI's JSON answers.
- **Alternative:** `jsonschema` or msgspec.

**Python `regex`** (tool)
- **Status:** ✅ Used now
- **What:** finds exact words and patterns in text.
- **Why:** gives the same answer every time, and handles Indian scripts well.
- **Helps:** finds banned words and codes; "secure" is not flagged as "cure".
- **Alternative:** Python's built-in `re` (enough for simple English).

**RapidFuzz** (tool)
- **Status:** ✅ Used now
- **What:** finds words that are nearly the same.
- **Why:** fast, MIT licence.
- **Helps:** finds the same text when AI misread a letter: the same subtitle in several frames, speech and subtitles, logo text, and old lines in a second draft. Never decides.
- **Alternative:** Python `difflib` (built in, slower).

**Qwen3** (model)
- **Status:** ✅ Used now, as the backup for Gemini (`4b-instruct`)
- **What:** a language model that understands text meaning.
- **Why:** open, Apache-2.0, and runs locally, so videos stay private.
- **Helps:** answers one small question, such as "does this line claim a cure?". `4b-instruct` on the PC, `14b` on the server.
- **Alternative:** Gemma (Google's open model family; check its terms).

---

## 3. Feedback and second draft

**Jinja2** (tool)
- **Status:** ✅ Used now
- **What:** fills blanks in ready-made text.
- **Why:** approved sentences are safer than AI-written ones.
- **Helps:** writes the fixes and the creator message.
- **Alternative:** Python's built-in `string.Template` (simpler, fewer features).

**Qwen3 4B for story and audience ideas** (model) · built on 25 December 2026
- **Status:** ✅ Used now, as the backup. Gemini does this first
- **What:** the same model that already checks the claims.
- **Why:** free, and already on this PC.
- **Helps:** says if the video has a hook, a clear message and an ending, and if it suits the audience. Ideas only, with the line as proof.
- **Alternative:** Gemini, which is now the main one. For private videos: a larger Qwen3-VL on a server **(our guess: better, not tested)**.

**Babel** (tool)
- **Status:** ⏳ Planned, Phase 10. Uninstalled on 27 December 2026, because no code used it. Install it again only if Phase 10 needs it
- **What:** handles translations, plurals, dates and numbers.
- **Why:** each language has its own rules.
- **Helps:** keeps feedback correct in English, Hindi and Telugu.
- **Alternative:** Project Fluent, or Python's built-in `gettext`.

**IndicTrans2 or Hy-MT3 1.8B** (models) · Version 2, offline only
- **Status:** ⏳ Planned, Phase 10. We need only one of them
- **What:** translation models.
- **Why:** give a first draft, so a person does not start from zero.
- **Helps:** draft Hindi and Telugu templates. A speaker of the language approves them.
- **Alternative:** each other **(R)**, or a human translator (safest).

**pysubs2** (tool)
- **Status:** ✅ Used now
- **What:** reads and writes subtitle files.
- **Why:** small, simple, MIT licence.
- **Helps:** gives the creator a corrected subtitle file.
- **Alternative:** the `srt` Python package (SRT files only).

**Python `difflib`** (tool)
- **Status:** ✅ Used now
- **What:** finds what changed between two texts.
- **Why:** already part of Python.
- **Helps:** shows which words differ between speech and subtitles, and spots a wrong promo code, such as "LOVE51" for "LOVE15".
- **Alternative:** diff-match-patch.

**SciPy** (tool)
- **Status:** ✅ Used now, only for a second draft
- **What:** a maths and science library.
- **Why:** has a fast, ready method to search for one sound inside another.
- **Helps:** in a second draft, checks if the same sound from draft 1 is still there. Our own code pairs the old and new problems.
- **Alternative:** our own sound-matching code with NumPy (slower).

**jsdiff** (tool)
- **Status:** ✅ Used now, only for a second draft
- **What:** compares two texts in the browser.
- **Why:** small. Hindi and Telugu need the extra `Intl.Segmenter` word splitter.
- **Helps:** marks changed words on the website.
- **Alternative:** diff-match-patch.

---

## 4. Run, store and show

**Ollama** (tool)
- **Status:** ✅ Used now
- **What:** downloads and runs AI models on our own computer.
- **Why:** easy to set up on Windows, free, no cost per call.
- **Helps:** runs Qwen3 and Qwen3-VL, the backup for Gemini.
- **Alternative:** llama.cpp **(R)**; vLLM for a busy server.

**DBOS** (tool)
- **Status:** ✅ Used now
- **What:** saves progress after each step of a long job.
- **Why:** works on Windows with SQLite; no extra server needed.
- **Helps:** an audit continues after a crash instead of starting again.
- **Alternative:** a simple jobs table in our database **(R)**; Temporal for large scale.

**Windows Job Object with `pywin32`** (tool)
- **Status:** ✅ Used now
- **What:** groups programs, so they all stop together.
- **Why:** a stopped step can leave ffmpeg running and using memory.
- **Helps:** closes leftover programs on our small PC.
- **Alternative:** `psutil` on the PC; Linux containers on the server **(R)**.

**FastAPI** (tool)
- **Status:** ✅ Used now
- **What:** builds an API, the link between the website and Python code.
- **Why:** quick to write, and works directly with Pydantic.
- **Helps:** handles upload, progress, results and sign-off.
- **Alternative:** Django with Django Ninja, or Flask.

**Next.js** (tool)
- **Status:** ✅ Used now
- **What:** a framework for building websites with React.
- **Why:** we already have Next.js pages to reuse.
- **Helps:** builds the pages for brand, upload, result and draft 2.
- **Alternative:** Vite with React; Streamlit for a quick demo.

**Tailwind CSS and Lucide** (tools)
- **Status:** ✅ Used now
- **What:** Tailwind sets colours, spacing and sizes. Lucide is an icon set.
- **Why:** free, and enough for our small website. We made our own buttons, labels and cards in `web\src\components\ui.tsx`.
- **Helps:** a clear report page with a word, icon and colour for each status.
- **Alternative:** shadcn/ui (in the first plan, not used), Mantine or MUI; Heroicons for the icons.

**SQLite** (tool) · on the PC
- **Status:** ✅ Used now
- **What:** a database kept in one file.
- **Why:** no setup needed.
- **Helps:** stores brands, rules, audits and decisions.
- **Alternative:** PostgreSQL from the first day.

**PostgreSQL** (tool) · on the server
- **Status:** ⏳ Planned, Phase 12
- **What:** a full database for many users.
- **Why:** free, reliable, and works with DBOS.
- **Helps:** replaces SQLite when more people use the tool.
- **Alternative:** MySQL or MariaDB (but DBOS would need a different database).

---

## 5. Test the tool

**pytest** (tool)
- **Status:** ✅ Used now
- **What:** runs automatic code tests.
- **Why:** simple, and the usual choice in Python.
- **Helps:** proves that planted mistakes are still caught after each change.
- **Alternative:** Python's built-in `unittest`.

**Hypothesis** (tool)
- **Status:** ❌ Not used. Uninstalled on 27 December 2026; our tests use hand-written cases
- **What:** invents many unusual inputs for tests.
- **Why:** finds cases we would not think of.
- **Helps:** tests empty text, odd times and strange words.
- **Alternative:** hand-written cases with pytest `parametrize`.

**axe-core** (tool)
- **Status:** ❌ Not used. Not installed
- **What:** checks if a website is usable for people with disabilities.
- **Why:** automatic and free.
- **Helps:** finds poor contrast and missing labels on our pages.
- **Alternative:** Lighthouse, or Pa11y.

**Label Studio Community** (tool)
- **Status:** ⏳ Planned, Phase 11
- **What:** a page where people mark problems in videos by hand.
- **Why:** free, and runs on Windows. **It sends usage data by default: turn this off and block the network first.**
- **Helps:** makes the correct answers that we compare the tool with.
- **Alternative:** a spreadsheet for small tests; CVAT **(R)**, but it needs WSL2 and Docker.

**jiwer** (tool)
- **Status:** ⏳ Planned, Phase 11
- **What:** counts wrong words in a transcript.
- **Why:** small and made for this job.
- **Helps:** measures each speech model's word errors.
- **Alternative:** Hugging Face `evaluate`.

**scikit-learn** (tool)
- **Status:** ⏳ Planned, Phase 11
- **What:** a library for machine learning and scoring.
- **Why:** has all the common measures ready.
- **Helps:** counts misses, false alarms and agreement between two people.
- **Alternative:** TorchMetrics, or our own short formulas.

**statsmodels** (tool)
- **Status:** ⏳ Planned, Phase 11
- **What:** a statistics library.
- **Why:** gives a likely range, not just one number.
- **Helps:** shows how sure we can be with few test videos.
- **Alternative:** SciPy (also has these ranges).

---

## 6. Later, only if needed

None of these is used or installed now.

| Tool | What it is | How it could help | Alternative |
|---|---|---|---|
| LightGBM | Model that learns from tables | Compare a post with the creator's usual result | XGBoost |
| MAPIE | Sets safe limits from scores | Decide when to send a check to a person | Our own limits from test data |
| Inspect AI | Tests and compares AI models | Choose between many models or prompts | Our own test script |
| OpenTimelineIO | Shares video editing timelines | Give editors markers at each problem | CSV list of times |
| GoRules Zen | Rule editor for non-coders | Let the team edit rules | Our own form page |
| Distill-MOS | Voice quality model | Second opinion on voice quality | DNSMOS |
| Tara | Hindi speech model | Second Hindi reader | SraVaani 1.5 |
| shadcn/ui | Ready-made buttons, cards and forms | If the website grows and needs many more parts | Mantine |

---

## 7. Do not use

None of these is used in the tool.

- **DOVER, FAST-VQA, pyiqa** (picture quality): non-commercial. **Use** UVQ 1.5.
- **COVER** (picture quality): licence conflict. **Use** UVQ 1.5.
- **NISQA and SCOREQ weights** (voice quality): non-commercial. **Use** DNSMOS.
- **NLLB-200** (translation): non-commercial. **Use** IndicTrans2 or Hy-MT3.
- **YOLOE, YOLO-World** (find objects): AGPL or GPL. **Use** SigLIP 2 and Qwen3-VL.
- **PyMuPDF** (read PDF): AGPL or paid. **Use** pypdfium2 and pdfplumber.
- **`dtw-python`** (line up two drafts): GPL. **Use** `difflib` and OpenCV.
- **`krippendorff`, `irrCAC`** (agreement between people): GPL. **Use** scikit-learn.
- **TRIBE v2** (imitates brain response): non-commercial, and no proven link to views.
- **DeepGaze, ResMem, RAFT** (attention, memory, motion): no proof that they predict viewing.
- **Fixed "blur below 100" rule, ffmpeg `blockdetect`:** failed our small test. **Use** UVQ as support only.
- **Whisper `small` for Hindi or Telugu:** too many word errors. **Use** the Hindi and Telugu models above.
- **Any views, sales, virality or creativity score:** not supported by evidence. **Use** status with counts.

---

## In short

- **Tools prepare, models read, code decides, a person signs off.**
- **Gemini watches the video. Qwen is the backup.** Whisper, PaddleOCR and CED-tiny always run, and also check Gemini.
- **Most important for the first full run (Phase 4):** ffmpeg, PySceneDetect, OpenCV, Silero VAD, faster-whisper, PaddleOCR, Qwen3-VL, Ollama and `regex`.
- **Tried on two real videos and invented ads.** The accuracy is not measured yet. See `table.md` for each model's mistakes.
- **Licences still to check:** CED-tiny, `pywin32`, FastAPI, Next.js, and the UVQ and DNSMOS weights.
