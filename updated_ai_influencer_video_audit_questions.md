# AI Influencer Video Audit: Research Questions and Answers

- The original research questions keep their original wording and order.
- Every answer is written in short, simple points.

## 1. Video Quality & Evaluation

### 1. What makes a video good or bad?

**A good video:**

- Starts with a strong hook and has a clear message.
- Shows and explains the product accurately.
- Has clear audio, visuals, lighting and editing.
- Feels natural and authentic to the creator.
- Is relevant to its target audience.
- Includes the required CTA (call to action) and advertising disclosures.

**A bad video may be:**

- Unclear or misleading.
- Irrelevant to the audience.
- Poorly produced.
- Unnatural.
- Non-compliant (it breaks a rule).

### 2. On what basis should an influencer video be judged? Which parts are hard rules, and which are quality judgements?

**Hard rules (pass/fail):**

- Correct product information.
- Approved claims.
- Required disclosures.
- Mandatory campaign messages.
- CTA, logo and brand requirements.

**Quality judgements (scored):**

- Creativity and storytelling.
- Engagement and pacing.
- Authenticity and presentation.

**Important:**

- Keep compliance and creative quality as separate scores.
- A high creative score must not hide a serious compliance failure.

### 3. How does the answer change between brands, products, campaigns, platforms, formats and countries?

The checks change according to:

- **Brand:** brand identity.
- **Product:** product type and approved claims.
- **Campaign:** objective, target audience and required messages.
- **Platform:** the rules of that platform.
- **Format:** reel, review, tutorial, unboxing and so on.
- **Country:** its advertising and legal requirements.

**Important:**

- Use the relevant brand brief and current rules for each audit.

### 4. What do advertising regulators and social platforms require of paid creator content in the markets these brands sell in?

**Country rules:**

- **India:** ASCI guidelines.
- **United States:** FTC endorsement and advertising guidance.
- **United Kingdom:** ASA/CAP rules.

**Platform rules:**

- **Instagram:** paid partnership labels.
- **YouTube:** paid promotion disclosures.
- **TikTok:** commercial content disclosures.

**What to do:**

- Check the latest official rules for the relevant country and platform.
- Check that paid relationships are clearly disclosed.
- Send unclear legal interpretations for human review.

### 5. What actually predicts that a video performs well? What evidence exists, and how strong is it?

**Possible performance indicators:**

- Strong hook and storytelling.
- Audience relevance.
- Useful or entertaining content.
- Creator credibility and authenticity.
- Clear product message and good pacing.
- Format suited to the platform.

**How strong is the evidence?**

- These factors may improve performance.
- They cannot guarantee views, engagement or sales.
- Evidence strength varies by platform and audience.
- Validate them using campaign results and real video data.

## 2. Video Performance & Brand Context

### 6. How should the brand context be used?

**Use it as the reference for evaluating the video. It should provide:**

- Brand and product information.
- Campaign objective and target audience.
- Approved and prohibited claims.
- Required messages, hashtags and CTA.
- Tone, visual identity, logo and product-use guidelines.
- Country, platform and disclosure requirements.

**Then:**

- Compare the video against these requirements.

### 7. Which parts of the context matter for a video audit, and which are noise?

**Important:**

- Product details.
- Campaign goals and audience.
- Approved claims.
- Mandatory messages and CTA.
- Platform and country.
- Relevant brand guidelines.

**Usually noise:**

- Unrelated company history.
- General internal information.
- Outdated documents.
- Details that do not affect the campaign.

**Rule to follow:**

- Use only information relevant to the specific video.

### 8. What is missing that you would need to ask the brand for?

- Product and campaign details.
- Campaign objective and target audience.
- Country and publishing platform.
- Approved and prohibited claims.
- Required messages, hashtags and CTA.
- Logo, visual and tone-of-voice guidelines.
- Disclosure requirements.
- Product-use instructions.
- Reference videos, if available.

### 9. What should happen when the context is wrong, thin or contradicts itself? (It sometimes does. See section 6.)

- Identify missing, outdated or conflicting information.
- Check the source and version of each guideline.
- Do not guess or treat uncertain claims as approved.
- Ask the brand for clarification.
- Flag the affected checks.
- Send high-risk conflicts for human review.

## 3. Video Audit Process

### 10. How should the audit work?

1. Receive the video and the relevant brand or campaign brief.
2. Extract speech, on-screen text, visuals, audio and caption information.
3. Compare the extracted information with brand and compliance requirements.
4. Check hard rules and evaluate content quality separately.
5. Record evidence, timestamps, severity and confidence for each finding.
6. Generate scores and practical improvement suggestions.
7. Return an approval recommendation, or send the video for human review.

### 11. What has to be read from the video: speech, on-screen text, visuals, sound, pacing, the caption?

**Analyse all of these:**

- **Speech:** use speech-to-text to capture spoken words and voice-over.
- **On-screen text:** use OCR to read text in video frames.
- **Visuals:** use computer vision to identify products, scenes and actions.
- **Sound:** analyse speech and background audio, and flag uncertain music licensing.
- **Pacing:** examine scene changes, pauses and editing.
- **Caption:** check the post caption, hashtags, claims and CTA.

**Important:**

- Keep timestamps and relevant frames as evidence.

### 12. How do you keep the result consistent when the same video is checked twice?

- Use standard evaluation criteria, scoring rules and prompts.
- Keep processing settings consistent.
- Track model, prompt and guideline versions.
- Store audit results and compare repeated runs.
- Test repeatability using the same sample videos.

### 13. How do you prove each finding to a person who disagrees with it?

**For every finding, provide:**

- Video timestamp.
- Relevant screenshot or frame.
- Exact spoken words or on-screen text.
- Related brand rule or guideline.
- Short explanation of why it is an issue.
- Severity and confidence level.

**Why this helps:**

- Each result can be traced and verified.

### 14. How do you handle Hindi, English, Hinglish and other Indian languages?

- Support Hindi, English, Hinglish and relevant regional languages.
- Use language-aware speech and text recognition.
- Handle sentences that mix languages.
- Preserve the original words as evidence.
- Provide translations where useful.
- Send unclear or low-confidence results for human review.

### 15. What should the system refuse to decide and pass to a human?

- Unclear medical, financial or other sensitive product claims.
- Conflicting or incomplete brand instructions.
- Legal interpretation or uncertain compliance.
- Music copyright or licensing decisions.
- Cultural sensitivity concerns.
- Poor-quality audio or video.
- Low-confidence findings.

### 16. What will one audit cost, and how long will it take?

**It depends on:**

- Video length and resolution.
- Model choice.
- API usage.
- Infrastructure.

**Main cost areas:**

- Video processing and frame extraction.
- Speech-to-text, OCR and computer vision.
- LLM analysis.
- Storage.

**How to find the real numbers:**

- Test around 100 representative videos.
- Measure the average cost and processing time per audit.
- Then optimise frame sampling and model usage.

## 4. Improvement Suggestions

### 17. How should improvements be suggested?

- Give clear, specific and practical suggestions.
- Mention what needs to change and where it occurs.
- Explain why the change matters.
- Explain how the creator can fix it.
- Include timestamps and examples wherever possible.

### 18. How do you turn a problem into an instruction a creator can act on (caption change, edit, voice-over, reshoot)?

**Turn each finding into a clear action:**

- **Caption change:** provide corrected wording.
- **Edit:** identify the scene and explain what to change.
- **Voice-over:** suggest clearer or approved wording.
- **Reshoot:** explain what needs to be recorded again and why.

**Avoid:**

- Vague feedback such as "make it better."

### 19. How do you order the suggestions?

Order them by risk and importance:

1. **Critical:** legal, disclosure or compliance issues.
2. **High:** inaccurate or unsupported product claims.
3. **Medium:** missing campaign messages or CTA.
4. **Low:** editing, pacing and presentation.
5. **Optional:** creative ideas to improve engagement.

### 20. How do you keep the creator's own style instead of making every video sound the same?

- Preserve the creator's natural tone, language, humour and storytelling.
- Suggest improvements instead of forcing a fixed script.
- Separate mandatory brand requirements from optional creative advice.
- Allow different ways to communicate the same approved message.

### 21. What changes on the second draft?

- Compare the new video with the previous version.
- Identify fixed, unresolved and newly introduced issues.
- Recalculate the relevant scores.
- Provide a before-and-after comparison.
- Confirm whether the video is ready or still needs review.

## 5. Testing & Accuracy

### 22. How do we know it works?

- Test the system on videos reviewed by human experts.
- Include different brands, platforms, languages and video types.
- Compare AI findings with expert decisions.
- Check the accuracy, consistency and usefulness of suggestions.
- Test whether creators can understand and apply the feedback.

### 23. How would you measure whether your audit is right?

**Use a human-labelled test dataset and measure:**

- Accuracy, precision, recall and F1 score.
- False-positive and false-negative rates.
- Consistency across repeated audits.
- Agreement with expert reviewers.
- Usefulness of creator suggestions.

**Important:**

- Measure compliance checks separately from subjective quality scores.

### 24. Which mistake is worse: passing a bad video or failing a good one? Does it depend on the problem?

**Yes, it depends on the issue.**

**Passing a bad video (false negative) is more serious for:**

- Legal compliance.
- Required disclosures.
- Misleading product claims.

**Failing a good video (false positive):**

- Wastes time.
- Can restrict creativity, especially for subjective quality judgements.

**What to do:**

- Use stricter checks for high-risk compliance issues.
- Use human review when confidence is low.

## 6. Additional Important Research Questions

*These are extra questions, separate from the original list.*

### 25. Should every issue have the same scoring weight?

- No.
- **More weight:** compliance, product accuracy and mandatory campaign requirements.
- **Less weight:** optional creative improvements.
- A critical compliance failure should override a high average score.

### 26. Should the system analyse the complete video or selected frames?

- Analyse the full audio.
- Extract video frames intelligently.
- Examine more frames around product demonstrations, claims, important actions and scene changes.
- This balances coverage, cost and processing time.

### 27. How should the system handle copyrighted music and background sounds?

- Detect and flag music that may require a licence.
- Do not assume that detection confirms whether its use is permitted.
- Send uncertain licensing cases for human review.

### 28. Should the system give one overall score or multiple scores?

**Give separate scores for:**

- Compliance.
- Brand alignment.
- Product accuracy.
- Content quality.
- Creative quality.

**Overall summary:**

- It may also be shown.
- It must not hide a critical failure in any category.

### 29. How should the system handle different levels of confidence?

- **High confidence:** show the finding and automate clear, low-risk checks.
- **Medium confidence:** explain the uncertainty and request verification where needed.
- **Low confidence:** send the finding for human review, especially for high-risk issues.

## Proposed System Structure

1. **Compliance Checker**
   - Checks disclosures and claims.
   - Checks product accuracy.
   - Checks brand and platform requirements.
2. **Video Quality Evaluator**
   - Evaluates hook, storytelling and clarity.
   - Evaluates audio, visuals and editing.
   - Evaluates audience relevance.
3. **Creator Improvement Assistant**
   - Provides timestamp-based suggestions.
   - Compares video drafts.

## Expected Audit Report

**For each video, the report should answer:**

- Does it meet compliance requirements?
- Does it match the brand and campaign guidelines?
- Is the product information accurate?
- How good is the content quality?
- What should the creator improve, and where?
- Can it be approved, or does it need human review?

**It should also include:**

- Separate scores.
- Evidence.
- Severity.
- Confidence levels.
- Actionable recommendations.

## Quick Summary Table

**1. Video Quality & Evaluation**

| No. | Question | Short answer |
|---|---|---|
| 1 | What makes a video good or bad? | Good: strong hook, clear, accurate, natural. Bad: unclear, misleading or breaks a rule |
| 2 | On what basis should an influencer video be judged? Which parts are hard rules, and which are quality judgements? | Hard rules are pass/fail. Quality is scored separately |
| 3 | How does the answer change between brands, products, campaigns, platforms, formats and countries? | Checks change with the brand, product, campaign, platform, format and country |
| 4 | What do advertising regulators and social platforms require of paid creator content in the markets these brands sell in? | Clearly disclose paid relationships. Follow the latest country and platform rules |
| 5 | What actually predicts that a video performs well? What evidence exists, and how strong is it? | Strong hook, relevance, trust and pacing may help, but nothing is guaranteed |

**2. Video Performance & Brand Context**

| No. | Question | Short answer |
|---|---|---|
| 6 | How should the brand context be used? | Use it as the reference and compare the video against it |
| 7 | Which parts of the context matter for a video audit, and which are noise? | Important: product, claims, messages, platform, country. Noise: unrelated or outdated details |
| 8 | What is missing that you would need to ask the brand for? | Product, campaign, audience, claims, CTA, guidelines and disclosure needs |
| 9 | What should happen when the context is wrong, thin or contradicts itself? (It sometimes does. See section 6.) | Do not guess. Flag it, ask the brand, and send high-risk conflicts to a person |

**3. Video Audit Process**

| No. | Question | Short answer |
|---|---|---|
| 10 | How should the audit work? | Receive, extract, compare, check, record evidence, suggest, then recommend approval or human review |
| 11 | What has to be read from the video: speech, on-screen text, visuals, sound, pacing, the caption? | All six, with timestamps and frames as evidence |
| 12 | How do you keep the result consistent when the same video is checked twice? | Use the same criteria, prompts and settings. Track versions and compare runs |
| 13 | How do you prove each finding to a person who disagrees with it? | Show the timestamp, frame, exact words, rule, reason, severity and confidence |
| 14 | How do you handle Hindi, English, Hinglish and other Indian languages? | Support mixed languages, keep the original words, and send unclear results to a person |
| 15 | What should the system refuse to decide and pass to a human? | Sensitive claims, legal questions, music rights, cultural concerns and low-confidence findings |
| 16 | What will one audit cost, and how long will it take? | Depends on video length, model, API usage and infrastructure. Measure with around 100 videos |

**4. Improvement Suggestions**

| No. | Question | Short answer |
|---|---|---|
| 17 | How should improvements be suggested? | Say what to change, where, why and how, with timestamps |
| 18 | How do you turn a problem into an instruction a creator can act on (caption change, edit, voice-over, reshoot)? | Choose a clear action: caption change, edit, voice-over or reshoot |
| 19 | How do you order the suggestions? | Critical, High, Medium, Low, then Optional |
| 20 | How do you keep the creator's own style instead of making every video sound the same? | Keep their tone, language and humour. Do not force a fixed script |
| 21 | What changes on the second draft? | Show fixed, unresolved and new issues, with a before-and-after comparison |

**5. Testing & Accuracy**

| No. | Question | Short answer |
|---|---|---|
| 22 | How do we know it works? | Compare AI findings with human expert decisions on different videos |
| 23 | How would you measure whether your audit is right? | Measure accuracy, precision, recall, F1, error rates, consistency and expert agreement |
| 24 | Which mistake is worse: passing a bad video or failing a good one? Does it depend on the problem? | Depends. Passing a bad video is worse for legal, disclosure and false claims |

**6. Additional Important Research Questions**

| No. | Question | Short answer |
|---|---|---|
| 25 | Should every issue have the same scoring weight? | No. Compliance and product accuracy get more weight |
| 26 | Should the system analyse the complete video or selected frames? | Full audio, plus more frames around important moments |
| 27 | How should the system handle copyrighted music and background sounds? | Flag it and send uncertain licensing cases to a person |
| 28 | Should the system give one overall score or multiple scores? | Separate scores. A summary must not hide a critical failure |
| 29 | How should the system handle different levels of confidence? | High: show it. Medium: verify it. Low: send it to a person |
