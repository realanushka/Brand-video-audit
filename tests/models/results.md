# Phase 2 results: each model alone

23 December 2026, on this PC (7.5 GB RAM, GTX 1650 Ti 4 GB). Small tests: they show what works and what breaks, not an accuracy rate.

| # | Test | Result | Time | Memory |
|---|---|---|---|---|
| 1 | Speech, `Tanishq2.mp4` (44 s) | **Partly.** "Tanishq" is right only with the brand-name hint. "home" was heard as "foam", "though" as "go to some extent" | 20 s, plus 4 s to load | 706 MB |
| 2 | Music only | **Passed with the 0.6 filter.** Two real tracks (30 s each) and one invented clip. One wrong "You" (0.90) in one track; the filter removes it | under 1 s to 6 s | 706 MB |
| 2b | Song with words, `Tanishq1.mp4` (21 s) | **Failed with our settings.** The voice filter kept 0.8 of 21.2 s, so the sung words were lost and one wrong word was written. With the filter off, sung lines are found but some words are wrong | 6 s | 706 MB |
| 4b | Screen text, `Tanishq1.mp4`, 10 frames | **Partly.** Logo exact in 7 of 10; "TANISHO" twice, "TANISHIQ" once. End-card names exact | 1.2 s a frame | 579 MB |
| 3 | Language check | **Passed.** 3 Hindi and 3 Telugu clips stopped; 2 English clips continued. Short Telugu clips were near 0.5, but never called English | a few seconds | not measured |
| 3b | Invented ad, `tests/media/invented_ad.mp4` | Code, offer and #ad on screen exact. Spoken LOVE51 written as "LOV51" or "L-O-V-E-5-1" | 5 s speech, 0.9 s a frame | 706 MB |
| 4 | Screen text, 10 real frames and 1 invented | **Partly.** 8 of 10 captions exact. LOVE51, 15%, the date and #ad exact. Look-alike code O0I1S5B8 was read as O0l1S5B8 | 1.7 s a frame, 5 s to load | 764 MB |
| 5 | Pictures, 2 frames | **Partly.** Valid JSON and true main action. Wrong on non-Latin writing (1 of 2); missed the ring on the hand | 88 s with loading, then 16 s | 78% on graphics card |
| 6 | Meaning | **Passed after a new wording.** Old wording 3 of 10. New wording 10 of 10, and 10 of 12 on new lines | 3 to 5 s a line | not measured |
| 7 | Stop Qwen in the middle | **Passed.** The model stayed until `unload()`, then memory was free in 2.5 s | - | - |
| 8 | DBOS restart | **Passed.** Step 1 did not run again | 10 s | - |

## What must change when we build

1. **Speech (Phase 4):** pass the brand and product names as `hotwords`.
2. **Speech (Phase 4):** do not use a segment as proof when `no_speech_prob` is 0.6 or more (starting value). With the hint, the invented word was "Tanishq" (0.66); without it, "You" (0.89). Real speech was 0.14 or less. Without this filter the hint can create false proof. Checked on both videos: it removed the wrong word and kept all 11 real lines.
2b. **Songs (Phase 4):** run the speech model a second time with the voice filter off. If it finds 3 or more words together that the first run did not have, with `no_speech_prob` under 0.6, add "Possible words in the music. Please listen." These words are never proof by themselves, and speech coverage is `partial`, not `nothing`. On four clips this rule found the song and gave no false alarm. The numbers are starting values.
3. **Speech against captions (Phase 4):** when they differ, show both and ask a person.
4. **Screen text (Phase 4):** join readings from several frames. The scores cannot be trusted alone: "TANISHO" scored 0.93 and the wrong code 0.95.
5. **Codes (Phase 5):** a code with O/0 or I/l/1 goes to a person. For spoken codes: give the right code as a hint, remove dashes and spaces, then compare. The hint did not hide LOVE15 or LOVE50. A spoken code that does not match goes to a person; it is never "wrong" by code alone.
6. **Claim question (Phase 5):** give Qwen the plain claim ("The product cures..."), not the rule ("Never say..."). Wording "B plain claim" is in `try_meaning_wording.py`. `audit/judge.py` uses it since Phase 3.
7. **Claims (Phase 5):** a person still confirms every claim. The two misses were a joke about tablets and a line with a hidden instruction.
8. **Pictures (Phase 4):** do not use Qwen's `non_latin_writing` or `product_visible` "no" as an answer.

## Time limits

The limits in `settings.toml` stay as they are. For a 120-second video: speech about 1 minute, screen text about 7 minutes. Scene allows about 70 frames at 16 s each.

## Decision: Phase 2 is done

Each test passed, or its backup plan is chosen:

| Test | Backup plan |
|---|---|
| 1 Speech | Names as a hint, compare with captions, a person listens |
| 2b Songs | Second listen without the voice filter, then "Please listen" |
| 4 Screen text | More frames, joined readings |
| 5 Pictures | One image per call, close look, a person checks products |

## Not tested yet

- A real creator ad with a promo code and a paid label. The one here is invented, with a computer voice and a plain background. Test a real one in Phase 4.
- Hinglish (mixed Hindi and English). Phase 10.

## Phase 5: claims and brands (24 December 2026)

| Way of asking | First 20 lines | 20 new lines | 16 hard lines | Time |
|---|---|---|---|---|
| One line at a time | 20 right | - | 15 right | 52 s for 20 |
| **Four lines, one answer** | 20 right | 20 right | 13 right, 2 real claims missed | 15 s for 20 |
| Four lines, a list of answers | 18 right | - | - | 27 s for 20 |

We use four lines, and ask again line by line when the answer is "denies", "unclear" or missing. Other brand names: 5 of 7 sets right; the 2 wrong ones were a promo code and "18 carat gold ring", which code now removes.

## Phase 6: sound and photos (24 December 2026)

| Test | Result | Time |
|---|---|---|
| CED-tiny, 4 clips with music | "Music" 0.42 to 0.92; 0.12 in the almost silent last window of Tanishq1 | 1 to 4 s a clip |
| CED-tiny, 3 clips without music | "Music" 0.03 or less | about 1 s |
| DNSMOS background, invented voice, more and more noise | 4.1, 3.8, 3.1, 2.2 | 1.6 s |
| DNSMOS background, Hindi and Telugu clips | 3.8, 2.5 (Hindi); 3.3, 3.6 (Telugu) | under 1 s |
| DNSMOS with music under the voice (Tanishq2) | 1.4, although the sound is professional. **Do not use it with music** | - |
| SigLIP 2 small copy and full file, 20 frames | Both 16 first, 20 in the first three | 0.2 s a picture |
| Part names, two readings | Agreed on 8 of 11 and 5 of 7 lines | 40 to 70 s |

Scripts: `try_sound.py`, `try_photos.py`. The limit for music is 0.3 and for noise 2.3 (starting values).
