# brand-video-audit

This folder is the tool itself. It checks an influencer's video for a brand **before it is posted**.

**You give:** the video, the brand, a short form, and the brief if there is one.
**You get:** a go-live decision with proof, what to fix, improvement areas, and a message for the creator.

**Google Gemini is the main viewer. Qwen on this PC is the backup.** Fixed rules in the code make the decision, and a person always signs off. For the whole project, see [`../README.md`](../README.md).

---

## Which part do you need?

| You want to | Go to |
|---|---|
| Use the tool on a PC where it is already installed | [Start it](#start-it) |
| Install it on a new PC | [Set it up on a new PC](#set-it-up-on-a-new-pc), then [Start it](#start-it) |
| Check one video without the website | [Without the website](#without-the-website) |
| Know that the code works | [Test it](#test-it) |
| Solve a problem | [If something goes wrong](#if-something-goes-wrong) |

All commands are for **PowerShell** on Windows. If your project is in another folder, change `D:\Video-Influencer-Audit` in the commands.

---

## Set it up on a new PC

Do this once. The full setup has not been tried on a second PC yet.

### Step 1. Install the programs

| Program | Version on this PC | Where |
|---|---|---|
| `uv` (it also gets Python 3.12) | 0.8.12 | https://docs.astral.sh/uv/ |
| Node.js | 22.18.0 | https://nodejs.org |
| FFmpeg, with `ffprobe` | 9.1 | https://ffmpeg.org/download.html |
| Ollama | 0.40.26 | https://ollama.com |

Open a **new** PowerShell window and check them. Each line must show a version.

```powershell
uv --version
node --version
ffmpeg -version
ffprobe -version
ollama --version
```

### Step 2. Choose where the big downloads go (optional)

Without this step, they go to your user folder on C:. These are the settings of this PC. Change the folders if you like. Then close PowerShell, quit Ollama, and open both again.

```powershell
[Environment]::SetEnvironmentVariable("OLLAMA_MODELS", "C:\ollama-models", "User")
[Environment]::SetEnvironmentVariable("OLLAMA_NUM_PARALLEL", "1", "User")
[Environment]::SetEnvironmentVariable("HF_HOME", "D:\hf-cache", "User")
[Environment]::SetEnvironmentVariable("PADDLE_PDX_CACHE_HOME", "D:\paddle-cache", "User")
[Environment]::SetEnvironmentVariable("UV_CACHE_DIR", "D:\uv-cache", "User")
```

### Step 3. Install the packages

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
uv venv --python 3.12
uv pip sync requirements.lock

Set-Location web
npm ci
Set-Location ..
```

### Step 4. Download the AI models

Stay in the `brand-video-audit` folder.

```powershell
# The two Qwen models, about 4.4 GB
ollama pull qwen3-vl:2b-instruct
ollama pull qwen3:4b-instruct

# The speech model. It must be downloaded now: the tool never downloads it during a check
.venv\Scripts\python -c "from faster_whisper import download_model; download_model('small')"

# The small model files, about 125 MB
New-Item -ItemType Directory -Force models\siglip2, models\dnsmos, models\ced-tiny
curl.exe -L --fail -o models\siglip2\vision_model_quantized.onnx https://huggingface.co/onnx-community/siglip2-base-patch16-224-ONNX/resolve/main/onnx/vision_model_quantized.onnx
curl.exe -L --fail -o models\dnsmos\sig_bak_ovr.onnx https://github.com/microsoft/DNS-Challenge/raw/master/DNSMOS/DNSMOS/sig_bak_ovr.onnx
curl.exe -L --fail -o ced-tiny.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/audio-tagging-models/sherpa-onnx-ced-tiny-audio-tagging-2024-04-19.tar.bz2
tar -xjf ced-tiny.tar.bz2 -C models\ced-tiny --strip-components 1
Remove-Item ced-tiny.tar.bz2
```

The screen-text models (PaddleOCR) download by themselves during the first check, so the first check needs the internet.

### Step 5. Add the private files

Ask the team for these. They are not in git.

| Put this | Here | Needed? |
|---|---|---|
| Brand details | `brands\atog.json`, `brands\moi_soi.json`, `brands\tanishq.json` | **Yes, before the first start.** Without them there is no brand to choose |
| Briefs | `brands\briefs\` | Only if you have a brief |
| Product photos and logos | `brands\photos\<brand>\<product>\` and `brands\photos\<brand>\logo\` | No. You can also add them on the Brands page |
| Gemini key | `gemini_key.txt` | No. See [Switch Gemini on](#switch-gemini-on) |

### Step 6. Check the setup

[Start the tool](#start-it), then run this in another PowerShell window:

```powershell
(Invoke-RestMethod http://127.0.0.1:8000/api/v1/health).checks
```

Every line should say `True`. `ollama` and `qwen_models` may say `False` while Ollama is closed. The tool starts Ollama by itself when it needs Qwen.

---

## Start it

Close other heavy programs first, because the PC has little memory.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.\start.cmd
```

1. Two windows open (engine and website), then the browser opens `http://127.0.0.1:3000`. The first start takes longer, because it prepares the website.
2. Choose **Check a video**, add the video, choose the brand and fill in the form.
3. Tick **"This video may be sent to Google"** if the client allows it. Then Gemini watches the video. Without the tick, Qwen does the work.
4. Wait. With Qwen, a 44-second video takes about 12 to 19 minutes. With Gemini, it took 5.4 to 6.2 minutes (three runs).
5. Answer the open questions, read the result, and sign off.

**Pause, Resume, Stop:** the buttons are at the bottom of the progress page.

- **Pause** stops the work and frees the memory. Finished steps are kept, and other videos can be checked in the meantime.
- **Resume** continues. The step that was interrupted starts again from its beginning.
- **Stop the check** ends it without a result. You can use "Run again" later.

To stop the whole tool, close both windows.

**Videos:** MP4 or MOV, up to 2 minutes and 200 MB. English only for now.

### Switch Gemini on

1. Make a key in Google AI Studio.
2. Save it as one line in `brand-video-audit\gemini_key.txt`. Git ignores this file. Never send the key to anyone.
3. Reload the page. You do not need to restart or build anything.
4. Tick the box for each video that may go to Google.

You can also put the key in the environment variable `GEMINI_API_KEY`. If both exist, the variable is used.

To use only this PC, write `provider = "qwen"` under `[story]` in `settings.toml`, then close both windows and run `start.cmd` again. Every change in `settings.toml` needs this restart.

### Start the two parts by hand

`start.cmd` does this for you. Do it by hand only to see errors better or to work on the code.

```powershell
# Window 1: engine
Set-Location D:\Video-Influencer-Audit\brand-video-audit
.venv\Scripts\python -m uvicorn api.main:app --host 127.0.0.1 --port 8000

# Window 2: website. "npm run dev" shows code changes at once
Set-Location D:\Video-Influencer-Audit\brand-video-audit\web
npm run dev
```

Then open `http://127.0.0.1:3000`. The list of all API addresses is at `http://127.0.0.1:8000/docs`.

### Without the website

Close the website windows first. Run only one audit at a time.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit

# One video (brands: atog, moi_soi, tanishq). Use the path of your own video
.venv\Scripts\python -m audit.run --video ..\samples\Tanishq2.mp4 --brand tanishq

# With a brief and a form
.venv\Scripts\python -m audit.run --video tests\media\invented_ad.mp4 --brand atog --brief atog_halo_valentine --form form.example.json

# To use Gemini here, add "outside_ok": true to the form file

# Open the newest report
Invoke-Item (Get-ChildItem runs -Directory | Sort-Object Name | Select-Object -Last 1 | Join-Path -ChildPath report.html)
```

The two example videos are not in git, so on a new PC use your own video. This run starts Ollama by itself if it needs Qwen. To stop it, press `Ctrl+C`.

---

## How it works

### The whole flow

```mermaid
flowchart TD
    U["You: video, brand, form, brief"] --> W["Website<br/>web/"]
    W --> E["Engine<br/>api/main.py, api/jobs.py"]
    DB[("Database<br/>data/app.sqlite3")] -->|"brand details and rules"| E
    E --> G["Get ready<br/>context.py, prepare.py"]

    G --> S["Speech<br/>speech.py"]
    G --> T["Words on the screen<br/>screen_text.py"]
    G --> Q{"Key, tick and<br/>a full answer?"}
    Q -->|"yes"| X["Gemini watches the video<br/>ask_gemini.py"]
    Q -->|"no"| Y["Qwen does the work<br/>the backup"]
    X --> V["Pictures<br/>scene.py"]
    Y --> V
    G --> M["Music and sound<br/>sound.py"]
    G --> P["Product photos<br/>product.py"]

    S --> L["One list with times<br/>timeline.py, parts.py"]
    T --> L
    V --> L
    M --> L

    L --> R["Exact rules, by code<br/>rules.py"]
    L --> K["Our tools check what Gemini said<br/>watch.py"]
    K --> J["Claims and other brands, by AI<br/>judge.py"]
    L --> I["Ideas and improvement areas<br/>tips.py, improve.py, story.py"]

    R --> C["Is there proof?<br/>verify.py, sort_out.py"]
    J --> C
    C --> D["Decision, by code only<br/>decide.py"]
    D --> O["Result and creator message<br/>report.py, advice.py"]
    I -->|"never changes the decision"| O
    P --> O
    O --> F["Result page<br/>result.tsx"]
    F --> H["A person answers and signs off"]
    H -->|"the answers update the decision"| D
```

The same AI (Gemini, or else Qwen) also names the parts and gives the ideas. The steps run one after another, because the PC has little memory. Before the decision, `close_look.py` reads important screen text once more, and the checks run again.

### Gemini or Qwen: who does what

| Job | Main | Backup |
|---|---|---|
| Describe the pictures | Gemini | `qwen3-vl:2b-instruct` |
| Claims and other brands | Gemini | `qwen3:4b-instruct` |
| Name the parts of the video | Gemini | `qwen3:4b-instruct` |
| Is the opening clear? | Gemini | `qwen3:4b-instruct` |
| Storytelling (6 points; 4 other points if nobody speaks) and audience fit | Gemini | `qwen3:4b-instruct`; without speech it says "could not tell" |
| Weak points with the time | Gemini, using times that our own tools measured | None: only Gemini gives these |
| Speech, screen text, music, product photos | Our own tools, always | None |
| The decision | Code, always | None |

**Qwen does the work when** there is no key, no tick, no internet, a limit is reached, or Gemini gives only half an answer. If only one part is missing (storytelling, or the words), Qwen does only that part.

**Our tools check Gemini:**

- **Another brand:** if only Gemini saw it, PaddleOCR reads that moment again, also with the picture turned.
- **A forgotten brand or claim:** Gemini gets a second, small question about only the words that our tools read. The two lists are joined, so one answer cannot hide what the other found.
- **Spoken words:** different words are shown as "may be misheard".
- **Music:** if only Gemini heard it, a person is asked to listen.
- **Claims:** a claim that Gemini finds always waits for a person. If Gemini misses one both times, only the exact word rules can still catch it. So watch the whole video before you sign off.

**What goes to Google:** the video, the brand and product names, the claims to check, the audience, the words that our tools read, and the post caption and tags. The brief and the brand files are not sent. Google can use content from the free plan to improve its products, so ask the client first. After the check, the tool asks Google to delete the video.

### The steps

The steps are in `audit\run.py`:

| Part | Steps | What happens |
|---|---|---|
| **1. Get ready** | `context`, `prepare` | Choose the rules; take out sound, cuts and pictures |
| **2. Read the video** | `speech`, `screen_text`, `ask_gemini`, `scene`, `sound`, `product` | Spoken words, words on the screen, Gemini's answer, pictures, music, product photos |
| **3. Put it together** | `timeline`, `watch`, `parts` | One list of everything, with times; compare Gemini with our tools |
| **4. Check** | `rules`, `judge`, `tips`, `verify` | Exact rules by code, meaning by AI, ideas, then the proof check |
| **5. Look again** | `close_look`, then `rules`, `judge`, `verify` again | Read important screen text once more |
| **6. Finish** | `decide`, `report` | The decision and the result |

### The four decisions

```mermaid
flowchart TD
    A["All checks are finished"] --> B{"Is there a proven problem?"}
    B -->|"yes"| C{"Can an edit solve it?"}
    C -->|"no"| D["Do not publish"]
    C -->|"yes"| E["Changes needed"]
    B -->|"no"| F{"Is an important check still open?"}
    F -->|"yes"| G["Needs a person"]
    F -->|"no"| H["Ready for your sign-off"]
```

| In the code | When |
|---|---|
| **Do not publish** | A proven problem that an edit cannot solve |
| **Changes needed** | A proven problem that can be fixed |
| **Needs a person** | An important check is still open |
| **Ready for your sign-off** | None of the above |

### Rules that we never break

- Unclear or failed is **never a pass**.
- AI reads and suggests. **Only code decides** (`audit\decide.py`). Gemini cannot pass a check.
- No tick means that the video never goes to Google. Each new draft needs its own tick.
- Every problem that is found needs proof: the exact words and the time.
- Ideas and improvement areas never change the decision.
- There are no scores, and the tool never says that music is allowed.

---

## Folders and files

| Path | What is inside |
|---|---|
| `audit\` | All the checks, one file for each step |
| `api\` | The engine: uploads, queue (`jobs.py`), database (`db.py`), words of the questions (`questions.toml`) |
| `web\` | The website. The result page is `web\src\components\result.tsx` |
| `rules\` | Rules for India, the platforms and other brands |
| `brands\` | Brand details, brand rules and briefs. **Private** |
| `templates\en\sentences.toml` | The sentences in the fixes, ideas and the creator message |
| `gemini_key.txt` | Your Google key. You make this file yourself. **Private** |
| `start.cmd` | Starts the engine and the website |
| `requirements.lock` | The exact Python packages |
| `settings.toml` | Gemini or Qwen, limits, model names and time limits |
| `models\` | Small model files |
| `tests\` | `unit\` for the code, `models\` for trying the AI models |
| `runs\` | One folder for each audit: `report.html`, `report.json` and the result of each step |
| `data\` | `app.sqlite3`: brands, rules, audits, answers and sign-offs |
| `form.example.json` | An example of the form, for a run without the website |

`gemini_key.txt`, `brands\`, `data\`, `runs\`, `models\` and all videos are **not in git**.

**Important:** `brands\` and `rules\` are copied into the database only once. After that, the website uses the database. So change brand details on the **Brands page**. A run without the website still reads the files.

**A new brand or brief:** add its file to `brands\` or `brands\briefs\`, then run this. It adds only what is new, and changes nothing else.

```powershell
.venv\Scripts\python -m api.seed
```

---

## Tools and models

| Job | Tool or model |
|---|---|
| Open and cut the video | FFmpeg, PySceneDetect, OpenCV |
| Speech | faster-whisper `small` |
| Words on the screen | PaddleOCR (PP-OCRv5) |
| **Main viewer:** pictures, claims, other brands, parts, storytelling, audience fit | Google Gemini (`gemini_model` in `settings.toml`) |
| **Backup** for the pictures | `qwen3-vl:2b-instruct`, in Ollama |
| **Backup** for the rest | `qwen3:4b-instruct`, in Ollama |
| Music and voice noise | CED-tiny, DNSMOS |
| Compare with product photos | SigLIP 2, OpenCV |
| Engine and database | FastAPI, DBOS, SQLite |
| Website | Next.js, React, Tailwind |

**Gemini has had 4 real runs on two videos (29 December 2026).** Keep Ollama and both Qwen models installed, because they are the backup. Gemini can cost money or reach a limit, depending on your Google plan.

---

## Test it

Last run: 30 December 2026. The website may stay open: the tests use their own database and ports.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit

# Code: about 2 minutes. The last result was "259 passed"
.venv\Scripts\python -m pytest tests\unit -q

# Website: about 1 to 2 minutes. Needs Chrome or Edge. The last result was "58 checks passed"
Set-Location web
npm run test:flow
```

**After you change the website code,** prepare it again. `start.cmd` does this only the first time.

```powershell
Set-Location D:\Video-Influencer-Audit\brand-video-audit\web
npm run build
```

---

## If something goes wrong

| What you see | What to do |
|---|---|
| "The web packages are missing" | Run `npm ci` in the `web` folder |
| Port 3000 is in use, or the engine cannot use port 8000 | The tool is already open, or the older `creator-audit-app` is. Close its windows first |
| There is no brand to choose | Add the files to `brands\`, then run `.venv\Scripts\python -m api.seed` |
| The speech step fails on a new PC | The speech model is missing. See step 4 of the setup |
| The page does not open | Wait a little, then reload. Check that both windows are still open |
| Pictures are not described, or AI checks failed | Run `ollama ps`. If it gives an error, start Ollama. Then use "Run again" |
| A red cross at "Gemini watches the video", with "Google was busy" | Nothing is wrong with your key. The tool tried 5 times, and Qwen does the work. For a Gemini result, stop the check and use "Run again" later |
| "Gemini did not answer" | Check the internet and the key. The reason is in `runs\<audit>\logs\`. Qwen has done the work |
| The Google box says that no key is saved | Save the key in `gemini_key.txt` |
| It is very slow | With Qwen this is normal. Close other programs. Do not run two audits at the same time |
| One step failed | Look in `runs\<audit>\logs\` |

---

## What is not done yet

- **Gemini has had only 4 real runs, on two videos.** It is faster. It forgot Chanel in the first run, and this is fixed. But it missed the Vogue logo in the newest Tanishq2 run, and this is still open. Accuracy and cost are not known yet.
- **Hindi and Telugu** are not built.
- **Accuracy is not proven.** It was tried on two real Tanishq videos and on invented ads, not on real creator ads with a brief.
- **No lawyer has approved the legal rules**, and nobody has approved the ready-made sentences.
- **There is no login.** The website works on this PC only.

---

## Read more

| File | For |
|---|---|
| [`../summary.md`](../summary.md) | The project in short, and the reading order |
| [`../process.md`](../process.md) | All commands, problems and solutions |
| [`../chart.md`](../chart.md) | All flowcharts |
| [`../script.md`](../script.md) | How to explain the result page |
| [`../images/`](../images/) | One note for each box on the result page |

**Private:** brand details, client videos and keys stay inside the team.
