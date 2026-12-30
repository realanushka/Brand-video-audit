# All phases in short

> **Confidential, team only.** Checked on 30 December 2026. Gemini became the main viewer on 29 December 2026; Qwen is the backup.

**How to read "Good result?"**

- **Yes** = worked well in our tests
- **Partly** = useful, but makes mistakes
- **Not known** = not really tested yet

All tests were small, so **we cannot say yet how accurate the tool is**.

## All phases in one look

| Phase | Status | What is left |
|---|---|---|
| 0. Agree the plan | **Not done** | A written yes from MarkGrid |
| 1. Set up the PC | **Done** | The PC has low memory |
| 2. Try each model | **Done** | Test on a real creator ad |
| 3. Brands and rules | **Done** | Answers from the brands, a lawyer's approval |
| 4. First full run | **Works** | A person must play the video and check the report |
| 5. Full rule checks | **Built and tested** | Test on a real creator ad |
| 6. Tips and full report | **Built and tested** | Brand photos, approval of our sentences |
| 7. API and database | **Built and tested** | Nothing big |
| 8. Website | **Built and tested** | A new person must try it without help |
| 9. Second draft | **Built and tested** | Test with a real ad, before and after the changes |
| Improvement areas (added to phases 6 and 8) | **Nine areas built,** with storytelling and audience fit (steps 1 and 2b) | Approved AI ideas for the hook, message and ending; "Useful" buttons |
| Gemini as the main viewer, Qwen as the backup (added to phases 4 to 9) | **Built, 4 real runs** on 2 videos | 10 to 15 videos with known answers |
| 10. Languages | **Not started** | Hindi, Hinglish, Telugu |
| 11. Real tests | **Not started** | Real creator videos, and people to judge them |
| 12. Server and handover | **Not started** | Server, login, README |

- **Does the project run?** Yes. We upload a video on the website and get a result.
- **Biggest gap:** for every real video, the first answer was "Needs a person". It becomes "Ready for your sign-off" only after a person answers the questions. There are fewer now: 3 for each Tanishq video, before 11 or 12.

---

## Overview of every phase, in points

**Phase 0. Agree the plan**
- Research all the questions, then write the plan (`execution.md`, `architecture_structure.md`).
- Get a written yes from MarkGrid. **This is still missing;** we went ahead without it.

**Phase 1. Set up the PC** (done)
- Install Python, ffmpeg, Ollama and the two Qwen AI models (now the backup).
- Check that every tool starts on this PC.

**Phase 2. Try each model alone** (done)
- Test speech, screen text, picture and meaning models one by one.
- Write down their mistakes, and choose a backup plan for the weak ones.

**Phase 3. Brands and rules** (done)
- Turn the details of ATOG, Moi Soi and Tanishq into rules.
- Add rules for Indian law and the platforms, and a sample brief.
- List the questions that only the brands can answer.

**Phase 4. First full run** (works)
- Split the video into pictures and sound.
- Read the speech, the screen text and the pictures.
- Put everything in time order, make a decision and write a report.

**Phase 5. Full rule checks** (built and tested)
- Check banned words, promo codes, paid labels, claims and other brand names.
- Check that every quote is really in the video.
- Read small important text a second time.

**Phase 6. Tips and full report** (built and tested)
- Find music, noise and the parts of the video, such as the hook and the ending.
- Compare the product with the brand's photos.
- Write fixes, ideas, a message for the creator and a subtitle file.

**Phase 7. API and database** (built and tested)
- Save brands, videos, results, answers and decisions in one database.
- Check one video at a time, and continue after a restart.

**Phase 8. Website** (built and tested)
- Upload a video, watch the progress and read the result.
- Music: say if you have the licence details. If not, copy a message for the creator.
- See first if the video can go live, and what to improve.
- Answer a few plain questions (only what was found or is unclear), then sign off. "I don't know" keeps a question open.
- Correct the brand details.

**Phase 9. Second draft** (built and tested)
- Upload the corrected video.
- See each old problem as Fixed, Still open or Cannot check, and see New problems.
- Watch both videos side by side, with the changed words marked.
- "Fixed" is shown only with proof.

**Improvement areas** (an addition to phases 6 and 8; steps 1 and 2b built)
- Show nine areas: first seconds, name, picture, sound, text, cuts, ending, storytelling and audience fit.
- Each one says Good, Can be better or Could not tell.
- For each idea: where, what to do, why, and when it is done.
- They are only ideas. They never stop a video.

**Gemini as the main viewer** (an addition to phases 4 to 9; built, 4 real runs on 2 videos)
- Gemini watches the whole video, if a person allowed it for this video.
- It does Qwen's work: pictures, claims, other brands, parts, storytelling and audience fit.
- It gets a second, small question about only the words, so that a forgotten brand or claim is found.
- It names weak points with the time, such as "Tanishq is first said late, at 0:36". These are only ideas.
- If nobody speaks in the video, it answers four questions for a visual ad.
- If Google is busy, the tool tries up to 5 times. Then Qwen does the work.
- Our tools check its brands, words and music: both agree, confirmed by a second look, or a person decides.
- Our rules still make the decision. Gemini can never pass or clear a check.
- No tool or model was removed. If Gemini cannot or may not be used, Qwen does the work.

**Phase 10. Languages** (not started)
- Add Hindi and Hinglish first, then Telugu.
- Test the rules again in each language. A native speaker approves the sentences.

**Phase 11. Tests with real videos** (not started)
- Two people judge each video without seeing the tool's answer. Then we compare.
- Count what the tool misses and where it is wrong. **Only then do we know how accurate it is.**

**Phase 12. Server and handover** (not started)
- Move to a server with bigger models. Add login and backups.
- Use the tool beside people first, with its answer hidden.
- Hand over the project with a README.

---

# Improvement areas, phase by phase

| Phase | Its part in the improvement areas | Status |
|---|---|---|
| 4. First full run | Gives the pictures, cuts, silence, volume, speech and screen text. All measurements use these | Already there, not changed |
| 6. Tips and full report | **The main part.** Before: at most 5 simple ideas. Now: seven measured areas, each with a reason and a "done when", and two AI areas: storytelling and audience fit | **Steps 1 and 2b built** |
| 7. API and database | Saves the areas together with the report. No new table | Works, code not changed |
| 8. Website | New "Improvement areas" section on the result page | **Step 1 built** |
| 9. Second draft | Compare the ideas of draft 1 and draft 2 | **Not built:** step 3 |
| 10. Languages | The name and the ending in Hindi and Telugu. Today: "Could not tell" | Not built |
| 11. Real tests | Check the limits (blurry, dark, too long) with real creator videos | Not done |

| Step | What | Status |
|---|---|---|
| 1. Measured checks | Seven areas: Good, Can be better or Could not tell | **Built,** 24 December 2026 |
| 2. AI ideas | Ideas for the hook, message and ending. The team approves each one before the creator sees it | Not built |
| 2b. Story and audience | Storytelling (6 points, or 4 if nobody speaks) and audience fit, from Gemini if it is allowed, else from Qwen3 4B | **Built,** 25 December 2026. The sixth point and the visual ad: 29 December 2026 |
| 3. Learning | "Useful" and "Not useful" buttons; ideas compared between drafts | Not built |

How to check it: see "Improvement areas" in `process.md`.

---

# Gemini as the main viewer, step by step

**Goal:** one upload. Gemini watches the video, our tools check it, and Qwen is the backup. Nobody copies answers from Google AI Studio by hand.

| Step | What | Status |
|---|---|---|
| G1. Read | Gemini watches the video: pictures, parts, brands, claims, words, music, hard-to-read text, main message, product moments | **Built** |
| G2. Compare | Our tools check each answer. For a missed logo they read the picture again, also turned | **Built** |
| G3. Show | New box "What Gemini saw" on the result page; better questions for the person | **Built** |
| G4. Switch | Gemini does Qwen's work. Qwen runs only without a key, a tick or a full answer | **Built,** 29 December 2026 |
| G5. Live test | Save a key, tick the box, check one video | **Done,** 29 December 2026: Tanishq2 in 5.6 minutes (Qwen: 18.3). Vogue found, Chanel forgotten |
| G5b. Second question | Ask again about only the words: brands and claims | **Built,** 29 December 2026. Chanel found in 6 of 6 tries |
| G5c. Busy Google | Up to 5 tries, then Qwen | **Built,** 29 December 2026. In one real run, the 4th try worked |
| G5d. Stricter questions | Weak points with the time, "what to do next", and no names of people | **Built,** 29 December 2026 |
| G5e. Visual ads | Four other questions if nobody speaks | **Built,** 29 December 2026. Tanishq1: 3 of 4 points in 3 tests on a copy, before 0 of 6 |
| G5f. Buttons | Pause, Resume and Stop on the progress page | **Built,** 29 December 2026 |
| G6. Measure | 10 to 15 videos with known answers, good and bad. Count the mistakes of Gemini and of Qwen | Not done, part of Phase 11 |
| G7. Decide | Only then: keep Gemini as the main viewer? Which old tools are still needed? | Not done |

| Problem found in Tanishq2 | Solution | Status |
|---|---|---|
| The Vogue logo was missed (read as "EFORCES") | Gemini names it, then our text reader looks again with the picture turned | **Partly:** found in 2 of 3 real runs. Gemini did not name it in the newest run |
| Wrong main message | Gemini writes it from the whole video | Built. A person checks it |
| Hard-to-read subtitles were called "good" | Gemini reports them as an idea | Built. Our own contrast check: **not built** |
| "foam" instead of "home" | Gemini is a third voice, next to speech and subtitles | **Works** on this video |
| The earring moment was missed | Gemini lists product moments | Built. Our tools do not check it |
| Every video says "Needs a person" | The person must still give the paid or unpaid, music and brand answers | **Not solved** by Gemini |

**Be careful:** if Gemini misses a claim both times, only the exact word rules can still catch it. Watch the whole video before you sign off.

**What we tested:** the switch and the backup, with invented answers. Before the switch, also one real answer from Google AI Studio with the real Tanishq2 video. Then 4 real runs with an answer: Tanishq2 three times (5.4 to 6.2 minutes) and Tanishq1 once (2.7 minutes), and the new questions on copies. **What we do not know:** how accurate it is on other videos, and its cost.

**To switch it on**

1. Make a key in Google AI Studio. Save it as one line in `brand-video-audit\gemini_key.txt`. Do not send it to anyone.
2. Reload the page. A restart or `npm run build` is not needed.
3. On "Check a video", tick **"This video may be sent to Google"**. Only for public videos, or if the client agreed. Google can use content from the free plan to improve its products.

To use only this PC again, write `provider = "qwen"` under `[story]` in `settings.toml`. Then close both windows and run `start.cmd` again.

---

# Details of phases 1 to 6

> The Qwen results below are from before the switch. They now tell how good **the backup** is. Gemini has 4 real runs on 2 videos.

Phases 7 to 9 are described in `process.md`.

## Phase 1. Set up the PC

**Goal:** make every tool start on this PC. **Status: done.**

**Complete:** project folders, Python packages, ffmpeg, Ollama and two AI models.

| Problem | Why | Solution |
|---|---|---|
| Two tools crash if opened together | Paddle and faster-whisper do not work in one program | Solved: we run them one after another, separately |
| Ollama did not start by itself | It probably looked in the old model folder | It worked today; check after the next restart |
| One audit stopped in the middle | The PC has only 7.4 GB memory | Close other programs; run one audit at a time |

| Tool | What it does | Good result? |
|---|---|---|
| Ollama | Runs the AI models on our PC | **Yes** |
| ffmpeg | Takes pictures and sound from a video | **Yes** |

---

## Phase 2. Try each model alone

**Goal:** find out what each model does well and where it makes mistakes. **Status: done.**

**Complete:** every model was tested, and we have a backup plan for each weak one.

| Problem | Why | Solution |
|---|---|---|
| No real creator ad was tested | We found none that we may use | We made a sample ad; ask MarkGrid for real ones |
| Hindi-English mix was not tested | The first version is English only | Test in Phase 10 |

| Tool | What it does | Good result? | What happened | What we do |
|---|---|---|---|---|
| faster-whisper | Turns speech into text | **Partly** | Wrote "foam" when the person said "home" | A person listens to doubtful words |
| faster-whisper | Finds words in a song | **Partly** | Missed the words of the song | It listens twice, then asks a person to listen |
| faster-whisper | Finds the language | **Yes** | Told English apart from Hindi and Telugu | Nothing needed |
| PaddleOCR | Reads text on the screen | **Partly** | Read 8 of 10 captions correctly; mixes up letter O and zero | It reads many pictures; a person checks codes |
| Qwen3-VL | Says what is in a picture | **Partly** | A person wore a ring, but the model did not see it | A person also checks the product; try a bigger model later |
| Qwen3 | Understands what a sentence means | **Partly** | First it mixed up "cures" and "does not cure" | We asked in a simpler way: 10 of 10 right, then 10 of 12. A person confirms |
| DBOS | Continues the work after a crash | **Yes** | Worked in a small test. Our audits use it since Phase 7 | Nothing needed |

---

## Phase 3. Brands and rules

**Goal:** turn brand details into rules that the tool can check. **Status: done.**

**Complete:** details and rules for ATOG, Moi Soi and Tanishq, India law and platform rules, one sample brief, and a reader for brand documents.

| Problem | Why | Solution |
|---|---|---|
| No list of banned words for Moi Soi and Tanishq | The brands have not given one | Ask them; until then the tool says "Not provided" |
| 28 questions have no answer | We have no reply from the brands | Send them; they are saved in the brand files |
| Law rules are not approved | No lawyer has read them | A person decides every law check |
| Instagram and TikTok ad-label rules are not confirmed | We could not open their rule pages | A person reads the live pages |

| Tool | What it does | Good result? | What happened |
|---|---|---|---|
| Our rule files | Keep the rules of each brand | **Yes** | All 3 brands and the brief open correctly |
| Document reader | Reads PDF, Word, PowerPoint and Excel | **Yes** | Found all 11 ATOG bans; a person approves each line |

---

## Phase 4. First full run

**Goal:** give one video, get one report. **Status: works**, but a person must still check the report against the video.

**Complete:** the tool reads speech, screen text and pictures, puts them in time order, and makes a report.

| Problem | Why | Solution |
|---|---|---|
| Nobody has checked the speech by listening | This step is still waiting | Play the video and compare it with the report |
| Slow: 9 to 14 minutes for a 44-second video | Describing pictures is slow on this PC | Use fewer pictures, or a server |
| Some words are wrong, such as "foam" | We use a small speech model | A person listens; try a bigger model later |
| Logos are read wrongly, such as "EFORCES" | The letters are small | Logo text is kept in a separate list |

| Tool | What it does | Good result? | What happened |
|---|---|---|---|
| ffmpeg, PySceneDetect, OpenCV | Take out pictures, sound and scene changes | **Yes** | Finished in under 30 seconds |
| faster-whisper | Speech to text | **Partly** | Most lines look right, a few words are wrong |
| PaddleOCR | Reads screen text | **Partly** | Read all 27 subtitle lines, but is weak on logos |
| Qwen3-VL | Describes pictures | **Partly** | Mostly right, but once "saw" a product that was not there |

---

## Phase 5. Full rule checks

**Goal:** find wrong promo codes, false claims, other brands and weak ad labels. **Status: built and tested.**

**Complete:** all these checks work. We put 10 mistakes in on purpose, and the tool pointed out all 10.

**In the real Tanishq video it found:** the brand name "Chanel" (0:36) and the words "In association with" (0:04). A person decides if they are a problem.

| Problem | Why | Solution |
|---|---|---|
| Every video says "Needs a person" | Law rules are not approved, music permission is unknown, and AI can be wrong | **Better since 25 December:** only relevant questions are left (Tanishq1: 11 to 3, Tanishq2: 12 to 3). A person still answers those |
| The tool checks all platforms, not only one | We did not say which platform the video is for | Fill in the form with platform and country |
| No real creator ad was tested | We have no video or permission | Ask MarkGrid for 5 to 10 videos |
| Tools that measure accuracy are not installed | They need real videos first | Install them when we get videos |
| A 2-minute video was not tested | We used only short videos | Run one long video |

| Tool | What it does | Good result? | What happened | What we do |
|---|---|---|---|---|
| Our Python rules | Check exact words, codes and labels | **Yes** | No correct line was wrongly marked "must fix" | Nothing needed |
| Qwen3 | Finds false claims | **Partly** | Easy lines: 20 of 20 right. Hard lines: 13 of 16 | It asks again; a person confirms |
| Qwen3 | Finds other brand names | **Partly** | 5 of 7 tests right | The brand decides |
| PaddleOCR | Reads codes and labels again, larger | **Partly** | Sometimes read only half a line | We keep the longer reading |

---

## Phase 6. Tips and full report

**Goal:** tell the creator what to improve. **Status: built and tested.**

**Complete:** music check, noise check, product photo check, ideas, "what is good", list of fixes, message for the creator, and a subtitle file. Ideas can never stop a video.

| Problem | Why | Solution |
|---|---|---|
| Product check is not really tested | We have no photos from the brands | Ask the brands for product photos and logos |
| Our ready-made sentences are not approved | Nobody has read and signed them | Read `brand-video-audit\templates\en\sentences.toml` and add your name |
| The "hook" (start of the video) was 18 seconds long | The AI marked too much as the start | Set a limit of a few seconds in the code |
| No ideas were given for the Tanishq video | Our checks were too few | Solved: the improvement areas now give one idea, about the ending |
| Limits, such as "too long a silence", are first guesses | No creator has checked them | Change them after testing real videos |

| Tool | What it does | Good result? | What happened | What we do |
|---|---|---|---|---|
| CED-tiny | Hears if there is music | **Yes** | Right on 7 of 7 clips | A person checks if the music is allowed |
| DNSMOS | Hears noise behind the voice | **Partly** | Called good sound bad because music was playing | Use it only when there is no music |
| SigLIP 2 | Finds the product using brand photos | **Not known** | We had no real brand photos to test | Test when the brands send photos |
| Qwen3 | Names the parts: hook, product, ending | **Partly** | Two tries gave the same answer for 8 of 11 lines | If the answers differ too much, use fixed parts |

---

## What to do next

1. **Ask MarkGrid** for a written yes and 5 to 10 real creator videos.
2. **Ask the brands** our 28 questions, and for banned words, product photos and a real brief.
3. **Play one video** beside its report, and check the words and times.
4. **Read and approve** our ready-made sentences.
5. **Set a limit** for the length of the hook.
6. **Make a backup:** copy the `brand-video-audit` folder to another drive. Commit to git only if you decide to.
7. **Test Gemini** on 10 to 15 videos with known answers (step G6).
8. **Try Phase 9** on the website, then decide about Phase 10 (Hindi, Hinglish and Telugu).

> If files disagree, follow `process.md`. `execution.md` is the first plan, written before the tool was built.
