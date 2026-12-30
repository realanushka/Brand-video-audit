# Chart: how the project works, and where every output is

Updated on 29 December 2026: Gemini is the main viewer, Qwen is the backup. Phases 1 to 9 are built. Phases 10 to 12 are not.

1. [All phases](#1-all-phases)
2. [What happens to one video](#2-what-happens-to-one-video)
   - [Tool and model for each step](#tool-and-model-for-each-step)
3. [How the decision is made](#3-how-the-decision-is-made)
4. [Where every output is](#4-where-every-output-is)
5. [Real example: everything taken from Tanishq2.mp4](#5-real-example-everything-taken-from-tanishq2mp4)
6. [See the output of any video](#6-see-the-output-of-any-video)

> **To see the charts:** in VS Code, open this file and press `Ctrl+Shift+V`. If you see code in place of a chart, install the free extension "Markdown Preview Mermaid Support".

---

## 1. All phases

```mermaid
flowchart TD
    P1["Phase 1: Set up the PC<br/>Python, Ollama, Qwen models"] --> P2["Phase 2: Try each model alone<br/>speech, screen text, pictures"]
    P2 --> P3["Phase 3: Brands and rules<br/>ATOG, Moi Soi, Tanishq, law, platforms"]
    P3 --> P4["Phase 4: First full run<br/>video in, report out"]
    P4 --> P5["Phase 5: Full rule checks<br/>exact rules, claims, proof, close look"]
    P5 --> P6["Phase 6: Tips and full report<br/>music, parts, ideas, creator message"]
    P6 --> P7["Phase 7: API and database<br/>saves audits, queue, reviews"]
    P7 --> P8["Phase 8: Website<br/>upload, result, sign-off"]
    P8 --> P9["Phase 9: Compare a second draft<br/>fixed, still open, new, cannot check"]
    P9 -.-> P10["Phase 10: Hindi, Hinglish, Telugu"]
    P10 -.-> P11["Phase 11: Tests with many real videos"]
    P11 -.-> P12["Phase 12: Server, login, handover"]
    classDef done fill:#e6f3ea,stroke:#1a6338,color:#1b211d
    classDef next fill:#f4f5f3,stroke:#8b958e,color:#55605a,stroke-dasharray:5 5
    class P1,P2,P3,P4,P5,P6,P7,P8,P9 done
    class P10,P11,P12 next
```

Green = built. Grey = not started.

---

## 2. What happens to one video

You upload once. Then the tool does these steps by itself, one after the other. The word in brackets is the name of the output file.

```mermaid
flowchart TD
    U["You upload the video, brand and brief<br/>website: Phase 8"] --> Q["The database saves it and puts it in a queue<br/>Phase 7"]
    Q --> C["Choose the rules for this brand<br/>(context) Phase 3"]
    C --> PR["Take out frames, sound, cuts and silence<br/>(prepare) Phase 4"]
    PR -->|sound| SP["Write down what is said<br/>(speech) Phase 4"]
    SP --> OCR["Read the text on the screen<br/>(screen_text) Phase 4"]
    PR -->|frames| OCR
    OCR --> AG{"Key, tick and<br/>a full answer?"}
    AG -->|yes| GM["Gemini watches the video<br/>(ask_gemini)"]
    AG -->|no| QB["Qwen does this work<br/>the backup"]
    GM --> SC["Describe the pictures<br/>(scene) Phase 4"]
    QB --> SC
    SC --> SO["Find music<br/>(sound) Phase 6"]
    SO --> PD["Compare with the brand's photos<br/>(product) Phase 6"]
    PD --> TL["Put everything in time order<br/>(timeline) Phase 4"]
    TL --> WA["Compare Gemini with our own tools<br/>(watch)"]
    WA --> PA["Find the parts: hook, product, ending<br/>(parts) Phase 6"]
    PA --> RU["Check exact rules: words, codes, labels<br/>(rules) Phase 5"]
    RU --> JU["Check claims with AI<br/>(judge) Phase 5"]
    JU --> TI["Collect ideas and improvement areas<br/>(tips) Phase 6"]
    TI --> VE["Check that every proof is real<br/>(verify) Phase 5"]
    VE --> CL["Look at important text again<br/>(close_look) Phase 5"]
    CL --> R2["Rules, claims and proof again<br/>(rules_2, judge_2, verify_2) Phase 5"]
    R2 --> DE["Make the decision<br/>(decide) Phase 4"]
    DE --> RE["Write the report, message and subtitles<br/>(report) Phase 6"]
    RE --> W["Result page<br/>Phase 8"]
    W --> PE["A person reviews and signs off<br/>Phases 7 and 8"]
    W --> N["The creator sends a corrected video:<br/>Upload the new draft. Phase 9"]
    N --> Q
```

### The second draft

The new video goes through all 21 steps again. Then code compares the two drafts. There is no AI in this part.

```mermaid
flowchart TD
    A["Each problem or open question of draft 1"] --> B{"Is it a problem<br/>in draft 2 too?"}
    B -- "Yes, with proof" --> S["STILL OPEN"]
    B -- "Not sure" --> C["CANNOT CHECK<br/>a person looks"]
    B -- "Looks fine" --> D{"Is there proof?<br/>all was read, no similar words,<br/>picture and sound really changed"}
    D -- No --> C
    D -- Yes --> F["FIXED"]
    C --> P{"A person answers"}
    P -- "No problem" --> D2{"Is the old part<br/>still in the video?"}
    D2 -- No --> F
    D2 -- Yes --> C
    P -- "Yes, a problem" --> S
    N["A problem that draft 1 did not have"] --> NN["NEW"]
```

If something was only a question in draft 1, and is fine in draft 2, it is called **answered**, not "Fixed".

### Improvement areas

```mermaid
flowchart LR
    F["Pictures, cuts"] --> M["Measure<br/>improve.py, no AI"]
    S["Sound, silence, volume"] --> M
    W["Speech and screen text"] --> M
    M --> G["GOOD<br/>it was measured"]
    M --> B["CAN BE BETTER<br/>where, what to do, why, done when"]
    M --> U["COULD NOT TELL<br/>a person looks"]
    B --> C["At most 5 ideas in the<br/>creator's message"]
    W --> Q{"Key saved and<br/>box ticked?"}
    Q -->|"yes"| GE["Gemini watches the video<br/>ask_gemini.py"]
    Q -->|"no"| QW["Qwen3 4B on this PC<br/>story.py, the backup"]
    GE -.->|"no answer"| QW
    QW --> P["Storytelling and audience fit:<br/>for example 5 of 6 points found"]
    GE --> P
    GE --> WP["Weak points with the time<br/>only from Gemini"]
```

They never change the decision. If nobody speaks in the video, Gemini gets four other questions for a visual ad.

### Tool and model for each step

The step names are the same as on the dashboard. **AI model** = a trained model gives the answer. **Code** = fixed rules that we wrote, with no AI.

| # | Step on the dashboard | Tool | AI model | What it does |
|---|---|---|---|---|
| 1 | Choose the rules | Our Python code | - | Picks the brand, law and platform rules for this video |
| 2 | Take pictures and sound from the video | **ffmpeg**, **OpenCV**, **PySceneDetect** | - | ffmpeg: sound, volume and silence. OpenCV: frames. PySceneDetect: cuts |
| 3 | Read the speech | **faster-whisper** | **Whisper small**, and Silero VAD to find where someone speaks | Writes the spoken lines with times |
| 4 | Read the text on the screen | **PaddleOCR** | **PP-OCRv5** mobile: one model finds the text, one reads English | Reads subtitles, labels, codes and logos |
| 5 | Gemini watches the video | Our Python code | **Gemini 3.5 Flash-Lite**, at Google | Only if you allowed it. Watches the whole video with sound: pictures, brands, claims, words, music, parts, story, audience and weak points. If Google is busy: up to 5 tries, then Qwen |
| 6 | Describe the pictures | Our Python code. Backup: **Ollama** | Gemini's answer from step 5. Backup: **Qwen3-VL 2B** | Says what each shot shows |
| 7 | Listen for music | **sherpa-onnx**, **ONNX Runtime** | **CED-tiny** for music, **DNSMOS** for voice quality | Finds when music plays. It does not name the song |
| 8 | Compare with the brand's photos | **ONNX Runtime** | **SigLIP 2** small | Finds the moments closest to the brand's photos. It does nothing when there are no photos |
| 9 | Put everything in time order | Our Python code, **RapidFuzz** | - | Joins all lines, and compares the speech with the subtitles |
| 10 | Compare Gemini with our own tools | Our Python code, **PaddleOCR** | **Gemini 3.5 Flash-Lite**, **PP-OCRv5** | Two small questions to Gemini about only the words. Reads a moment again when only Gemini saw a brand. Compares words and music |
| 11 | Find the parts of the video | Our Python code. Backup: **Ollama** | Gemini's answer. Backup: **Qwen3 4B** | Names the hook, product, offer and ending |
| 12 | Check the exact rules | Our Python code | - | Searches for banned words, codes and paid labels, and checks the music answers |
| 13 | Check the claims | Our Python code. Backup: **Ollama** | Gemini's answers. Backup: **Qwen3 4B** | Health, money and other claims, and names of other brands |
| 14 | Collect ideas | Our Python code. Backup: **Ollama** | Gemini's answers for storytelling, weak points and audience fit. Backup: **Qwen3 4B** | Finds long silence, low volume and long shots. Measures blur and light with **OpenCV**. Gives ideas and the nine improvement areas |
| 15 | Check every proof | Our Python code | - | Makes sure that every quote is really in the video |
| 16 | Look at important moments again | **PaddleOCR**, **OpenCV** | **PP-OCRv5** mobile | Reads important small text again, larger |
| 17 | Check the exact rules (second time) | Our Python code | - | Same as step 12, with the new readings |
| 18 | Check the claims (second time) | Backup only: **Ollama** | **Qwen3 4B**, only without Gemini and if new text was found | Same as step 13 |
| 19 | Check every proof (second time) | Our Python code | - | Same as step 15 |
| 20 | Make the decision | Our Python code | - | Chooses the decision. **AI is never used here** |
| 21 | Write the report | **Jinja2**, **pysubs2** | - | Writes the report, creator message and subtitle file |

**The rest of the project**

| Part | Tool |
|---|---|
| Compare two drafts | Our Python code, **RapidFuzz** (words), **SciPy** (sound), **OpenCV** (pictures) |
| Mark the changed words on the page | **jsdiff** |
| Website | **Next.js**, React, Tailwind CSS |
| API: connects the website and the checks | **FastAPI**, Uvicorn |
| Queue: one video at a time, continues after a restart | **DBOS** |
| Database | **SQLite** |
| Runs the Qwen models (the backup) on this PC | **Ollama** |
| Tests | pytest, Playwright |

**Good to know**

- **Your video goes to Google only when its box "This video may be sent to Google" is ticked** and a key is saved. Then these are sent: the video, the words read from it, the caption and tags, the brand and product names, the claims to check and the audience. The brief and the brand files are not sent. Afterwards the tool asks Google to delete the video.
- Without the tick, everything stays on this PC.
- All tools are free, except Gemini, which can cost money or reach a limit.
- The two Qwen models use the graphics card. The other models use the processor.
- The model names are in `brand-video-audit\settings.toml`.

---

## 3. How the decision is made

AI never makes the decision. Fixed code does it, and a person signs off.

```mermaid
flowchart TD
    A["All rule results"] --> B{"Is a problem proven,<br/>and it cannot be fixed?"}
    B -->|yes| N["Do not publish"]
    B -->|no| D{"Is a problem proven,<br/>and it can be fixed?"}
    D -->|yes| CH["Changes needed"]
    D -->|no| E{"Is an important check<br/>still open?"}
    E -->|yes| H["Needs a person<br/>(the page says: Not yet,<br/>3 things to confirm)"]
    E -->|no| G["Ready for your sign-off"]
    H --> I["A person answers plain questions,<br/>one at a time"]
    I -->|"cleared, or a problem"| A
    I -->|"I don't know: stays open"| H
    G --> S["A person signs off"]
```

---

**Before the decision, code sorts the checks** (`audit/sort_out.py`). Only found, unclear or failed checks become questions. "Nothing found", reminders and notes are shown, but they do not stop the video and are never called a pass.

---

## 4. Where every output is

### The main folder

Every audit gets its own folder:

```text
D:\Video-Influencer-Audit\brand-video-audit\runs\DATE-TIME-BRAND
```

The website and the PowerShell command both save here. A website audit has 4 extra letters or numbers at the end of the name.

```mermaid
flowchart LR
    V["One audit folder<br/>runs / DATE-TIME-BRAND"] --> A["Taken from the video"]
    V --> B["Checks"]
    V --> D["Final results"]
    A --> A1["video.mp4"]
    A --> A2["frames: all pictures"]
    A --> A3["audio.wav: the sound"]
    A --> A4["speech.json: spoken lines"]
    A --> A5["screen_text.json: text on screen"]
    A --> A6["scene.json: what the pictures show"]
    A --> A7["sound.json: music"]
    A --> A8["prepare.json: cuts, silence, volume"]
    B --> B1["timeline.json: all lines together"]
    B --> B2["rules, judge, verify .json"]
    D --> D1["decide.json: the decision"]
    D --> D2["report.html: open this one"]
    D --> D3["subtitles.srt"]
```

### What is taken from the video

| What | File in the audit folder | Where inside the file |
|---|---|---|
| **Copy of the video** | `video.mp4` or `video.mov` | - |
| **Frames** (pictures) | `frames\0000.jpg`, `0001.jpg`, ... | - |
| **Time of each frame** | `prepare.json` | `data` > `frames` |
| **Small frames** for the picture AI | `frames_small\` | - |
| **Sound** | `audio.wav` | - |
| **Spoken lines**, with times | `speech.json` | `items` |
| **Language** of the speech | `speech.json` | `data` > `languages` |
| **Unclear words** and possible song words | `speech.json` | `data` > `doubtful` and `possible_words` |
| **Text on the screen**, with time, place and frame | `screen_text.json` | `items` |
| **What the pictures show** | `scene.json` | `items` |
| **Everything Gemini said** | `ask_gemini.json` (only if it was allowed) | `data` > `said` and `areas` |
| **Gemini compared with our tools** | `watch.json` | `data` > `compared`, `brands` and `words` |
| **Music**: start and end | `sound.json` | `data` > `music` |
| **Voice** quality | `sound.json` | `data` > `voice` |
| **Cuts** (new shots) | `prepare.json` | `data` > `cuts` |
| **Silence** | `prepare.json` | `data` > `silences` |
| **Volume** and video length | `prepare.json` | `data` > `loudness` and `seconds` |
| **Brand-photo matches** and logo times | `product.json` | `data` > `closest` and `logo_at` |

### What the tool makes from it

| What | File in the audit folder | Where inside the file |
|---|---|---|
| **All lines together**, in time order | `timeline.json` | `items` |
| **Speech and subtitles that differ** | `timeline.json` | `data` > `differences` |
| **Parts** of the video | `parts.json` | `data` > `parts` |
| **Rules** used for this video | `context.json` | `data` > `rules` |
| **Rule results** | `verify_2.json` (the final ones) | `data` > `results` |
| **Close look** at small text | `close_look.json` | `items` and `data` > `moments` |
| **Ideas** and good points | `tips.json` | `data` > `tips` and `good` |
| **Improvement areas** | `tips.json` | `data` > `areas` |
| **Blur and light** of each picture | `tips.json` | `data` > `pictures` (`blur`: 0 sharp, 1 blurry) |
| **Decision** and counts | `decide.json` | `data` |
| **Creator message** | `report.json` | `data` > `message` |
| **Subtitle file** | `subtitles.srt` | Open with Notepad or a video player |
| **Full report** | **`report.html`** | Double-click it |
| Your form answers | `input.json` | `form` |
| Messages and errors of each step | `logs\` | - |

**These are not always there**

| File or folder | When it exists |
|---|---|
| `subtitles.srt` | Only when speech was read |
| `audio.wav` | Only when the video has sound |
| `photos\` | Only when the brand has product photos |
| `proof\` | Only when you added proof files |
| `pack.json`, `brand_photos\` | Only in website audits: the brand data and photos used |
| `compare.json` | Only for a second draft: where each old finding is in the new video, and if both videos are the same |

### Places outside the audit folder

All in `D:\Video-Influencer-Audit\brand-video-audit`.

| What | Where |
|---|---|
| Database: website audits, reviews, decisions, sign-offs, brand facts | `data\app.sqlite3` |
| **What happened to each old problem** (second draft) | `data\app.sqlite3`, table `draft_links`. See it with **"See what changed"** on the website |
| Queue of the audits | `data\dbos.sqlite3` |
| Videos uploaded on the website | `data\videos\` |
| Uploaded brand and proof files | `data\files\` (made at the first upload) |
| Rules | `rules\` (law, platforms) and `brands\` |
| Sentences for the creator message | `templates\en\sentences.toml` |

**Remember:** after a review on the website, the new decision is in the database and on the result page. `decide.json` keeps the first decision. "Delete the video" on the website deletes the whole audit folder.

---

## 5. Real example: everything taken from Tanishq2.mp4

Your own run from 24 December 2026, **with Qwen, before Gemini**. The first Gemini run is in `runs\20261229-135717-tanishq-9f54`. Folder of this example: [`runs\20261224-122118-tanishq`](runs/20261224-122118-tanishq). The links open the real files. If you delete the folder, they stop working.

| What | Result | File |
|---|---|---|
| Length | 43.8 seconds | [prepare.json](runs/20261224-122118-tanishq/prepare.json) |
| Frames | **146** pictures | [frames](runs/20261224-122118-tanishq/frames) |
| Sound | The full sound | [audio.wav](runs/20261224-122118-tanishq/audio.wav) |
| Spoken lines | **11** | [speech.json](runs/20261224-122118-tanishq/speech.json) |
| Text on the screen | **129** readings, many are the wall logo | [screen_text.json](runs/20261224-122118-tanishq/screen_text.json) |
| Picture descriptions | **22**, one for each shot | [scene.json](runs/20261224-122118-tanishq/scene.json) |
| Music | 0:00 to 0:43, the whole video | [sound.json](runs/20261224-122118-tanishq/sound.json) |
| Cuts | 21 | [prepare.json](runs/20261224-122118-tanishq/prepare.json) |
| Long silence | None | [prepare.json](runs/20261224-122118-tanishq/prepare.json) |
| Volume | -14.3 LUFS (good) | [prepare.json](runs/20261224-122118-tanishq/prepare.json) |
| Subtitle file | 12 subtitles, 3 spoken lines to check | [subtitles.srt](runs/20261224-122118-tanishq/subtitles.srt) |
| Decision | **Needs a person**, 13 of 13 checks wait | [decide.json](runs/20261224-122118-tanishq/decide.json) |
| Full report | - | [report.html](runs/20261224-122118-tanishq/report.html) |

### Frames

6 of the 146 pictures:

| 0:00.8 | 0:02.7 | 0:05.9 | 0:12.1 | 0:23.0 | 0:26.1 |
|---|---|---|---|---|---|
| <img src="brand-video-audit/runs/20261224-122118-tanishq/frames/0008.jpg" width="110"> | <img src="brand-video-audit/runs/20261224-122118-tanishq/frames/0022.jpg" width="110"> | <img src="brand-video-audit/runs/20261224-122118-tanishq/frames/0037.jpg" width="110"> | <img src="brand-video-audit/runs/20261224-122118-tanishq/frames/0049.jpg" width="110"> | <img src="brand-video-audit/runs/20261224-122118-tanishq/frames/0088.jpg" width="110"> | <img src="brand-video-audit/runs/20261224-122118-tanishq/frames/0100.jpg" width="110"> |

- The first 3 seconds have 5 pictures a second, and the rest has 2 a second. There is one more after each cut, and more when new text appears.
- The name is only a number. The time of each picture is in `prepare.json`.

### Spoken lines

| Time | What the tool heard |
|---|---|
| 0:02.3 to 0:05.9 | Everything you wear does make headlines go to some extent. |
| 0:06.5 to 0:11.0 | How do you use this influence to champion Indian fashion in particular, |
| 0:11.2 to 0:14.3 | whether it comes to your jewelry, your clothing choices, |
| 0:14.6 to 0:17.6 | or even craftsmanship on this global stage that you occupy? |
| 0:17.9 to 0:21.5 | Everywhere I go, I love talking about my country and our culture |
| 0:21.5 to 0:24.5 | and the designers and the art that comes from our country. |
| 0:24.9 to 0:27.5 | And I like to carry a bit of foam with me |
| 0:27.5 to 0:31.1 | and if I can kind of help people recognize designers |
| 0:31.1 to 0:35.8 | or get to know new designers by wearing something then I feel like that's a job well done. |
| 0:36.1 to 0:40.2 | Like for example I'm of course in Chanel today but I have a piece of Tanishq on. |
| 0:40.5 to 0:43.1 | I think I try to balance it as much as I possibly can. |

### Speech and subtitles that differ

| Time | Heard | On the screen |
|---|---|---|
| 0:02.3 | go | though |
| 0:24.9 | foam | home |

Please listen to these two. The tool may have misheard.

### Text on the screen

Without the logo on the wall, very short text, and text read in only one frame. "Frames" = how many pictures had this text.

| Time | Text | Frames | Best picture |
|---|---|---|---|
| 0:02.4 to 0:03.8 | Everything you wear does | 9 | [0022.jpg](runs/20261224-122118-tanishq/frames/0022.jpg) |
| 0:04.0 to 0:05.0 | make headlines though, | 5 | [0027.jpg](runs/20261224-122118-tanishq/frames/0027.jpg) |
| 0:05.4 to 0:06.0 | to some extent. | 4 | [0032.jpg](runs/20261224-122118-tanishq/frames/0032.jpg) |
| 0:06.5 to 0:08.5 | How do you use this influence | 5 | [0036.jpg](runs/20261224-122118-tanishq/frames/0036.jpg) |
| 0:09.0 to 0:10.5 | to champion Indian fashion | 4 | [0039.jpg](runs/20261224-122118-tanishq/frames/0039.jpg) |
| 0:10.7 to 0:11.5 | in particular, whether it | 3 | [0043.jpg](runs/20261224-122118-tanishq/frames/0043.jpg) |
| 0:13.0 to 0:14.5 | your clothing choices, | 3 | [0052.jpg](runs/20261224-122118-tanishq/frames/0052.jpg) |
| 0:14.4 to 0:14.5 | your clothing choices | 2 | [0056.jpg](runs/20261224-122118-tanishq/frames/0056.jpg) |
| 0:14.8 to 0:15.5 | or even craftsmanship on | 3 | [0057.jpg](runs/20261224-122118-tanishq/frames/0057.jpg) |
| 0:16.0 to 0:16.5 | this global stage | 2 | [0060.jpg](runs/20261224-122118-tanishq/frames/0060.jpg) |
| 0:17.0 to 0:17.5 | that you occupy? | 2 | [0062.jpg](runs/20261224-122118-tanishq/frames/0062.jpg) |
| 0:18.0 to 0:19.8 | Everywhere I go, I love talking | 7 | [0064.jpg](runs/20261224-122118-tanishq/frames/0064.jpg) |
| 0:20.0 to 0:21.6 | about my country, our culture, | 8 | [0075.jpg](runs/20261224-122118-tanishq/frames/0075.jpg) |
| 0:21.8 to 0:23.1 | the designers, the art that | 4 | [0080.jpg](runs/20261224-122118-tanishq/frames/0080.jpg) |
| 0:25.0 to 0:27.0 | I like to carry a bit of home | 6 | [0095.jpg](runs/20261224-122118-tanishq/frames/0095.jpg) |
| 0:27.5 to 0:29.0 | with me and if I can help | 4 | [0099.jpg](runs/20261224-122118-tanishq/frames/0099.jpg) |
| 0:29.5 to 0:31.0 | people recognise designers | 7 | [0108.jpg](runs/20261224-122118-tanishq/frames/0108.jpg) |
| 0:31.5 to 0:32.6 | or get to know new designers | 3 | [0113.jpg](runs/20261224-122118-tanishq/frames/0113.jpg) |
| 0:33.0 to 0:33.7 | by wearing something, | 3 | [0114.jpg](runs/20261224-122118-tanishq/frames/0114.jpg) |
| 0:34.0 to 0:34.5 | then I feel like that's | 2 | [0118.jpg](runs/20261224-122118-tanishq/frames/0118.jpg) |
| 0:35.0 to 0:36.0 | a job well done. | 3 | [0120.jpg](runs/20261224-122118-tanishq/frames/0120.jpg) |
| 0:36.2 to 0:37.5 | For example, I'm, of course, | 5 | [0122.jpg](runs/20261224-122118-tanishq/frames/0122.jpg) |
| 0:37.7 to 0:38.5 | in Chanel today, but I have | 4 | [0127.jpg](runs/20261224-122118-tanishq/frames/0127.jpg) |
| 0:38.9 to 0:40.3 | a piece of Tanishq on. | 6 | [0136.jpg](runs/20261224-122118-tanishq/frames/0136.jpg) |
| 0:40.5 to 0:41.5 | I think I try to balance it as | 4 | [0138.jpg](runs/20261224-122118-tanishq/frames/0138.jpg) |
| 0:42.0 to 0:43.0 | much as I possibly can. | 3 | [0142.jpg](runs/20261224-122118-tanishq/frames/0142.jpg) |
| 0:43.2 to 0:43.5 | IN ASSOCIATION WITH | 2 | [0145.jpg](runs/20261224-122118-tanishq/frames/0145.jpg) |
| 0:43.2 to 0:43.5 | TANISHQ | 2 | [0145.jpg](runs/20261224-122118-tanishq/frames/0145.jpg) |
| 0:43.2 to 0:43.5 | A TATA PRODUCT | 2 | [0145.jpg](runs/20261224-122118-tanishq/frames/0145.jpg) |

A few lines are misread. This is normal for small text. The full list, also with the logo, is in [screen_text.json](runs/20261224-122118-tanishq/screen_text.json).

### What the pictures show

Written by the AI. **It can be wrong**, so a person must look.

| Time | What the AI saw | Picture |
|---|---|---|
| 0:00.0 to 0:00.8 | A museum exhibit with various sculptures and artworks displayed in a dark gallery. (may show sensitive content; please look) | [0002.jpg](runs/20261224-122118-tanishq/frames/0002.jpg) |
| 0:00.8 to 0:01.7 | A golden, sculpted piece of jewelry with a pink gemstone in the center is displayed against a black background. | [0008.jpg](runs/20261224-122118-tanishq/frames/0008.jpg) |
| 0:01.7 to 0:02.7 | A golden, flowing substance is dripping from a sculpted object. | [0015.jpg](runs/20261224-122118-tanishq/frames/0015.jpg) |
| 0:02.7 to 0:03.7 | Two women are shaking hands in a dimly lit room. | [0022.jpg](runs/20261224-122118-tanishq/frames/0022.jpg) |
| 0:03.7 to 0:04.8 | Two women are talking in a room with a large golden sculpture and a multi-tiered lamp in the background. | [0026.jpg](runs/20261224-122118-tanishq/frames/0026.jpg) |
| 0:04.8 to 0:05.9 | A woman wearing glasses is standing in a dimly lit environment with warm lighting. | [0030.jpg](runs/20261224-122118-tanishq/frames/0030.jpg) |
| 0:05.9 to 0:10.6 | A panel of five women are seated on a stage for a discussion or event. | [0037.jpg](runs/20261224-122118-tanishq/frames/0037.jpg) |
| 0:10.6 to 0:12.1 | Two women are sitting on a stage, one speaking into a microphone while the other listens. | [0045.jpg](runs/20261224-122118-tanishq/frames/0045.jpg) |
| 0:12.1 to 0:13.5 | A close-up of an ornate, gold-colored necklace with intricate designs, gemstones, and floral patterns. | [0049.jpg](runs/20261224-122118-tanishq/frames/0049.jpg) |
| 0:13.5 to 0:14.7 | A close-up of an ornate, gold-colored jewelry piece with intricate designs and gemstones. | [0054.jpg](runs/20261224-122118-tanishq/frames/0054.jpg) |
| 0:14.7 to 0:17.9 | Two women are sitting on a stage, one speaking into a microphone while the other listens. | [0061.jpg](runs/20261224-122118-tanishq/frames/0061.jpg) |
| 0:17.9 to 0:21.5 | A woman is speaking into a microphone. | [0070.jpg](runs/20261224-122118-tanishq/frames/0070.jpg) |
| 0:21.5 to 0:23.0 | A close-up of a gold and red ornate jewelry piece with intricate designs and gemstones. | [0082.jpg](runs/20261224-122118-tanishq/frames/0082.jpg) |
| 0:23.0 to 0:24.7 | a close-up of a glittery, mesh-like fabric | [0088.jpg](runs/20261224-122118-tanishq/frames/0088.jpg) |
| 0:24.7 to 0:26.1 | A panel of five women are seated on a stage for a fashion event, with the text 'OF FASHION' displayed on the wall behind them. | [0094.jpg](runs/20261224-122118-tanishq/frames/0094.jpg) |
| 0:26.1 to 0:29.5 | A woman is speaking into a microphone at an event. | [0100.jpg](runs/20261224-122118-tanishq/frames/0100.jpg) |
| 0:29.5 to 0:30.7 | Two women are seated in a crowd, watching an event. | [0105.jpg](runs/20261224-122118-tanishq/frames/0105.jpg) |
| 0:30.7 to 0:32.5 | A group of people are seated in chairs at an event, watching something. | [0110.jpg](runs/20261224-122118-tanishq/frames/0110.jpg) |
| 0:32.5 to 0:33.6 | A woman wearing a colorful headscarf and traditional attire is shown in a close-up shot. | [0114.jpg](runs/20261224-122118-tanishq/frames/0114.jpg) |
| 0:33.6 to 0:40.4 | A woman is speaking into a microphone at an event. | [0124.jpg](runs/20261224-122118-tanishq/frames/0124.jpg) |
| 0:40.4 to 0:43.1 | A panel of five women are seated on a stage for a fashion event. | [0140.jpg](runs/20261224-122118-tanishq/frames/0140.jpg) |
| 0:43.1 to 0:43.8 | The image shows a black and white graphic with the text 'VOGUE' and 'FORCES' partially obscured by horizontal bars, and a stylized abstract shape below. (may show sensitive content; please look) | [0145.jpg](runs/20261224-122118-tanishq/frames/0145.jpg) |

### Parts of the video

Named by the AI from the spoken lines. "Other talk" can also mean that its two readings did not agree.

| Part | Time |
|---|---|
| Hook | 0:00.0 to 0:17.9 |
| Other talk | 0:17.9 to 0:21.5 |
| Product | 0:21.5 to 0:27.5 |
| Other talk | 0:27.5 to 0:31.1 |
| Claims and offer | 0:31.1 to 0:36.1 |
| Product | 0:36.1 to 0:40.5 |
| Other talk | 0:40.5 to 0:43.8 |

### What a person must check first

| Check | Found | Time | Picture |
|---|---|---|---|
| Music needs permission for this brand, this platform and these dates. | Music | 0:00.0 | - |
| A paid video needs a clear label for long enough. | IN ASSOCIATION WITH | 0:04.4 | [0033.jpg](runs/20261224-122118-tanishq/frames/0033.jpg) |
| Another brand is named. Ask the brand if this is allowed. | Chanel | 0:36.1 | - |

---

## 6. See the output of any video

**On the website:** open an audit. "What the tool read", at the bottom of the result page, has every line.

**In PowerShell:** run the first block. It chooses your newest finished audit.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
$r = (Get-ChildItem runs -Directory | Where-Object { Test-Path "$($_.FullName)\report.json" } | Sort-Object Name | Select-Object -Last 1).FullName
function Read-Output($name) { Get-Content "$r\$name.json" -Raw -Encoding UTF8 | ConvertFrom-Json }
$r
```

For another audit, write its folder: `$r = "runs\20261224-122118-tanishq"`

Then run the line that you need:

```powershell
# Open the folder, the frames or the report
Invoke-Item $r
Invoke-Item "$r\frames"
Invoke-Item "$r\report.html"

# Listen to the sound
Invoke-Item "$r\audio.wav"

# Spoken lines
(Read-Output speech).items | Format-Table start, end, text -Wrap

# Text on the screen
(Read-Output screen_text).items | Where-Object { -not $_.block } | Format-Table start, end, frame, text -Wrap

# What the pictures show
(Read-Output scene).items | Format-Table start, end, frame, text -Wrap

# Music: start and end in seconds. No lines means that no clear music was found
(Read-Output sound).items | Format-Table start, end, text

# Time of each frame
(Read-Output prepare).data.frames | Format-Table time, file

# Cuts, silence and volume
(Read-Output prepare).data | ForEach-Object { "Length: $($_.seconds) s"; "Volume: $($_.loudness) LUFS"; "Cuts: $($_.cuts -join ', ')"; "Silence: $(($_.silences | ForEach-Object { $_ -join ' to ' }) -join ', ')" }

# Subtitles (only when speech was read)
Get-Content "$r\subtitles.srt" -Encoding UTF8

# Decision
(Read-Output decide).data | Select-Object decision, must_fix, waiting, checks_total | Format-List

# Creator message
(Read-Output report).data.message
```
