// Clicks through the website like a person. Uses a temporary database and invented AI answers. About 1 minute.
// Needs Chrome or Edge. It makes its own build and uses ports 8010 and 3010, so the real website may stay open.
import { spawn, execFileSync } from "node:child_process";
import { mkdtempSync, rmSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { createConnection } from "node:net";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), ".."), root = path.dirname(web);
const folder = mkdtempSync(path.join(tmpdir(), "flow-")), shots = process.env.SHOTS, site = "http://127.0.0.1:3010";
const busy = (port) => new Promise((ok) => { const s = createConnection(port, "127.0.0.1"); s.on("connect", () => { s.destroy(); ok(true); }).on("error", () => ok(false)); });
for (const port of [8010, 3010]) if (await busy(port)) { console.log(`Port ${port} is in use. Close the other test first.`); process.exit(1); }
if (shots) mkdirSync(shots, { recursive: true });

const clip = path.join(folder, "my ad.mp4");
execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=360x640:d=10:r=15", "-f", "lavfi", "-i", "sine=d=10", "-pix_fmt", "yuv420p", "-shortest", clip]);
const env = { ...process.env, WEB_BUILD: ".next-test", API_PROXY_TARGET: "http://127.0.0.1:8010" }, next = path.join(web, "node_modules/next/dist/bin/next");
const kept = readFileSync(path.join(web, "tsconfig.json")), keptEnv = readFileSync(path.join(web, "next-env.d.ts"));   // a build rewrites these two
try { execFileSync(process.execPath, [next, "build"], { cwd: web, env, stdio: "pipe" }); } catch (e) { console.log(String(e.stdout), String(e.stderr)); process.exit(1); }
finally { writeFileSync(path.join(web, "tsconfig.json"), kept); writeFileSync(path.join(web, "next-env.d.ts"), keptEnv); }
const kids = [], logs = [];
const start = (cmd, args, cwd) => { const p = spawn(cmd, args, { cwd, env }); for (const s of [p.stdout, p.stderr]) s.on("data", (x) => logs.push(String(x))); kids.push(p); return p; };
const kill = (p) => { try { execFileSync("taskkill", ["/pid", String(p.pid), "/t", "/f"], { stdio: "ignore" }); } catch {} };
const python = path.join(root, ".venv/Scripts/python.exe");
const engine = () => start(python, [path.join(web, "tests/engine.py"), folder, "8010"], root);
const until = async (url) => { for (let i = 0; i < 120; i++) { try { if ((await fetch(url)).ok) return; } catch {} await new Promise((r) => setTimeout(r, 250)); } throw new Error("did not start: " + url); };

let passed = 0, browser;
const ok = (yes, name) => { if (!yes) throw new Error("FAIL " + name); passed++; console.log("PASS " + name); };
try {
  let api = engine();
  start(process.execPath, [next, "start", "-H", "127.0.0.1", "-p", "3010"], web);
  await Promise.all([until("http://127.0.0.1:8010/api/v1/brands"), until(site)]);
  browser = await chromium.launch({ channel: "chrome" }).catch(() => chromium.launch({ channel: "msedge" }));
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } }), errors = [];
  page.setDefaultTimeout(10000);
  page.on("pageerror", (e) => errors.push(String(e)));
  const shot = async (name) => { if (shots) await page.screenshot({ path: path.join(shots, name + ".png"), fullPage: true }); };
  const see = async (text, name) => { await page.getByText(text).first().waitFor(); ok(true, name); };
  const save = async (where) => {        // wait until the page shows the new report
    await Promise.all([page.waitForResponse((r) => r.url().endsWith("/report")), where.getByRole("button", { name: "Save" }).click()]);
    await page.waitForTimeout(150);
  };
  const save2 = async () => {             // the question box
    await Promise.all([page.waitForResponse((r) => r.url().endsWith("/report")), page.locator("#questions").getByRole("button", { name: "Save and go on" }).click()]);
    await page.waitForTimeout(150);
  };
  const wide = () => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);

  await page.goto(site);
  await see("There are no audits yet", "empty home page");
  await page.getByRole("main").getByRole("link", { name: "Check a video" }).first().click();
  await page.getByRole("button", { name: "Start the check" }).click();
  await see("Choose the brand, the video", "a missing answer is explained");
  const fill = async () => {
    await page.locator('option[value="atog"]').waitFor({ state: "attached" });
    await page.getByLabel("Brand (needed)").selectOption("atog");
    await page.getByLabel("Draft or published").selectOption("draft");
    await page.getByLabel("Video file").setInputFiles(clip);
    await page.locator('option[value="atog_halo_valentine"]').waitFor({ state: "attached" });
    await page.getByLabel("Brief", { exact: true }).selectOption("atog_halo_valentine");
    await page.getByLabel("Is there music").selectOption("yes");
    await page.getByLabel("Do you have the licence details?").selectOption("yes");
    await page.getByLabel("Track name").fill("Test song");
  };
  await page.getByLabel("Is there music").selectOption("yes");
  ok(await page.getByLabel("Track name").count() === 0, "music: no long form before it is needed");
  await page.getByLabel("Do you have the licence details?").selectOption("ask");
  await see(/Please send us the details of the music/, "music: 'not yet' gives a message for the creator");
  ok(await page.getByLabel("Track name").count() === 0 && await page.locator("pre").getByText("paid ads").count() === 1, "music: 'not yet' has nothing to fill in");
  await shot("music-ask");
  await fill();
  ok(await page.getByLabel("Is it allowed in paid ads?").count() === 1, "music: the paid ads question is shown");
  await page.getByLabel("Will it be a paid ad").selectOption("no");
  ok(await page.getByLabel("Is it allowed in paid ads?").count() === 0, "music: not a paid ad, so no paid ads question");
  await page.getByLabel("Will it be a paid ad").selectOption("");
  ok(await page.getByLabel("Product", { exact: true }).inputValue() !== "", "the brief fills in the product");
  const google = page.getByLabel(/This video may be sent to Google/);
  ok(!(await google.isChecked()), "Google: nothing is allowed before a person ticks the box");
  await google.check();
  await shot("upload");
  await page.getByRole("button", { name: "Start the check" }).click();
  await page.getByText(/of 21 steps are finished/).waitFor({ timeout: 40000 });      // the first audit can start slowly
  ok(true, "progress page");
  await page.getByRole("button", { name: "Pause" }).click();
  await see("Press Resume to continue", "Pause: the check waits");
  await shot("paused");
  await page.getByRole("button", { name: "Resume" }).click();
  await page.getByRole("button", { name: "Pause" }).waitFor({ timeout: 10000 });
  ok(true, "Resume: the check goes on");
  await shot("progress");
  const decision = page.getByTestId("decision");
  await decision.waitFor({ timeout: 40000 });
  const state = () => decision.getAttribute("data-decision");
  ok(await state() === "Changes needed" && /^Not yet: \d+ problems? to fix$/.test(await decision.innerText()), "a word banned by the client gives Changes needed");
  await see("Do not send it yet", "the message has a warning");
  await page.waitForFunction(() => document.querySelector("video")?.readyState >= 1);
  const hit = page.locator("li[data-rule]", { hasText: "cures" }).first();
  await hit.getByRole("button", { name: /Play the video at/ }).first().click();
  await page.waitForFunction(() => document.querySelector("video").currentTime > 2.5);
  ok(true, "a click on the time moves the video");
  const improve = page.locator("#improve");
  ok(await improve.locator("li[data-area]").count() === 9, "nine improvement areas are shown");
  ok(await improve.locator('li[data-area="ending"]', { hasText: "Can be better" }).getByText("Done when:").count() === 1, "an area says what to do, why, and when it is done");
  ok(await improve.locator('li[data-area="story"]').count() === 1 && await improve.locator('li[data-area="audience"]').count() === 1, "storytelling and audience fit are shown");
  ok(await page.getByText("The five areas").count() === 1 && await page.getByText("Before posting").count() === 1, "five areas, and reminders instead of questions");
  const watched = page.locator("#gemini");
  ok(await watched.getByText("An invented main message").count() === 1 && await watched.getByRole("row", { name: /Music/ }).getByText("Not confirmed: a person decides").count() === 1, "Gemini: the comparison is shown");
  await shot("result");

  const rule = await hit.getAttribute("data-rule"), row = page.locator(`li[data-rule="${rule}"]`);
  await row.getByRole("button", { name: "Yes, a problem" }).click();
  await row.getByRole("button", { name: "Save" }).click();
  await see("Write a short reason and your name", "a review needs a reason and a name");
  await row.getByLabel("Why?").fill("It is a claim");
  await row.getByLabel("Your name").fill("Test person");
  await save(row);
  await row.getByText("Yes, a problem. It is a claim").waitFor();
  ok((await page.locator("pre").innerText()).includes("cures"), "a confirmed problem is in the creator message");
  await shot("changes");

  const firstDraft = page.url(), second = path.join(folder, "my ad draft 2.mp4");      // the invented answers for this name are other words
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=360x640:d=10:r=15", "-f", "lavfi", "-i", "sine=f=300:d=10", "-pix_fmt", "yuv420p", "-shortest", second]);
  await page.getByRole("link", { name: "Upload the new draft" }).click();
  await see("Upload draft 2", "the new-draft page opens");
  await see(/Asked to change in draft 1/, "it lists what the creator was asked to change");
  await page.getByRole("button", { name: "Check the new draft" }).click();
  await see("Choose the new video.", "a missing new video is explained");
  await page.getByLabel("New video file").setInputFiles(clip);
  await page.getByRole("button", { name: "Check the new draft" }).click();
  await see(/the same file as the last draft/, "the same file is refused");
  await page.getByLabel("New video file").setInputFiles(second);
  await shot("new-draft");
  await page.getByRole("button", { name: "Check the new draft" }).click();
  await page.getByRole("link", { name: "See what changed since draft 1" }).click({ timeout: 40000 });
  await see("What changed: draft 1 and draft 2", "the compare page opens");
  const group9 = (name) => page.locator("section", { has: page.getByRole("heading", { name: new RegExp(`^${name} \\(`) }) }), cure = page.locator(`li[data-rule="${rule}"]`);
  ok(await group9("Cannot check").locator(`li[data-rule="${rule}"]`).count() === 1, "a removed word is not 'Fixed' without proof");
  ok(await page.locator("del", { hasText: "cures" }).count() > 0 && await page.locator("ins", { hasText: "soft" }).count() > 0, "changed words are marked");
  await page.waitForFunction(() => [...document.querySelectorAll("video")].filter((v) => v.readyState >= 1).length === 2);
  await cure.getByRole("button", { name: /Play draft 1 at/ }).click();
  await page.waitForFunction(() => document.querySelectorAll("video")[0].currentTime > 2.5);
  ok(await page.evaluate(() => document.querySelectorAll("video")[1].currentTime) === 0, "a time button plays the right draft");
  await shot("compare");
  await cure.getByRole("button", { name: "No problem" }).click();
  await cure.getByLabel("Why?").fill("The line is gone");
  await Promise.all([page.waitForResponse((r) => r.url().endsWith("/compare")), cure.getByRole("button", { name: "Save" }).click()]);
  await group9("Fixed").locator(`li[data-rule="${rule}"]`).waitFor();
  await see("Test person checked the new draft", "a person's answer makes it 'Fixed', with the name");
  await shot("compare-fixed");
  await page.setViewportSize({ width: 390, height: 844 });
  ok((await wide()) <= 0, "fits on a phone: the compare page");
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto(firstDraft);
  await see("Open draft 2", "the first draft has a link to the second");
  const box = page.locator("#questions"), later = box.getByTestId("later");
  const counts = async () => (await page.getByText(/\d+ of \d+ questions answered/).innerText()).match(/\d+/g).map(Number);
  const current = () => box.locator("form").getAttribute("data-rule");
  await row.getByRole("button", { name: "Change my answer" }).click();
  await row.getByRole("button", { name: "Yes, it is okay here" }).click();
  await row.getByLabel("Why?").fill("Checked");
  await save(row);
  const [first, total] = await counts(), skipped = await current();
  ok(await box.getByRole("button", { name: "Save and go on" }).isDisabled(), "a question cannot be saved without an answer");
  await shot("question");
  await box.getByRole("button", { name: "I don’t know" }).click();
  ok(await current() !== skipped && (await counts())[0] === first && await later.locator("li").count() === 1, "I don't know: the next question comes, and nothing is counted as answered");
  const answered = await current();
  await box.getByRole("radio").nth(0).check();
  await box.getByLabel("Note (not needed)").fill("half written");
  await see(/It goes to “Problems to fix”/, "each answer says what it will do");
  await shot("question-answer");
  await save2();
  ok((await counts()).join() === [first + 1, total].join() && await current() !== answered, "an answer is counted, and the next question comes");
  await box.getByRole("radio").last().check();
  const wrongOne = await current();
  await save2();
  await page.locator(`#fix li[data-rule="${wrongOne}"]`).waitFor();
  ok(await state() !== "Ready for your sign-off", "the second answer puts it under Problems to fix");
  const fixRow = page.locator(`#fix li[data-rule="${wrongOne}"]`);
  await fixRow.getByRole("button", { name: "Change my answer" }).click();
  await fixRow.locator("button.border-stop").locator("xpath=preceding-sibling::button").click();
  await fixRow.getByLabel("Why?").fill("A mistake");
  await save(fixRow);
  while (await box.locator("form").count()) { await box.getByRole("radio").nth(0).check(); await save2(); }
  ok(await later.locator("li").count() === 1 && await state() !== "Ready for your sign-off", "a question with I don't know keeps the video open");
  await shot("question-later");
  await later.getByRole("button", { name: "Answer it" }).click();
  ok(await current() === skipped, "it can be answered later");
  await box.getByRole("radio").nth(0).check();
  await save2();
  await box.waitFor({ state: "detached" });
  ok((await counts()).join() === [total, total].join(), "the page counts the answers");
  ok(await state() === "Ready for your sign-off", "all checks answered: Ready for your sign-off");
  await page.getByRole("button", { name: "Sign off this video" }).click();
  await see("then tick the box", "sign-off: the whole video must be watched first");
  await page.getByRole("checkbox", { name: /I watched the whole video/ }).check();
  await page.getByRole("button", { name: "Sign off this video" }).click();
  await see("Signed off by Test person", "sign-off");
  const result = page.url();

  await page.goto(site + "/upload");
  await fill();
  await page.getByLabel(/This video may be sent to Google/).check();          // the same answers as the first time
  await page.getByRole("button", { name: "Start the check" }).click();
  await see("This is a saved result", "the same upload gives the saved result");

  await page.goto(site + "/brands/atog");
  await page.getByRole("button", { name: "Add never-say words" }).click();
  await page.getByLabel("Words or phrases").fill("lovely\nmiracle");
  await page.getByLabel("Where does the list come from?").fill("Test email");
  await page.getByRole("button", { name: "Save the words" }).click();
  await see(/now marked “Re-check needed”/, "never-say words are saved and old audits are marked");
  await page.getByRole("button", { name: "Write the answer" }).first().click();
  await page.getByLabel("The brand's answer").fill("Yes");
  await page.getByRole("button", { name: "Save the answer" }).click();
  await see("Answered (1)", "a brand question can be answered");
  await page.getByRole("button", { name: /^Correct / }).first().click();
  await page.getByLabel("Where does it come from?").fill("Test email");
  await page.getByRole("button", { name: "Save the correction" }).click();
  await see("saved as a new version", "a fact can be corrected");
  await shot("brand");

  await page.goto(result);
  await see("Re-check needed.", "the old result shows Re-check needed");
  await page.getByRole("button", { name: "Run again" }).click();
  await page.waitForURL((u) => u.href.split("?")[0] !== result.split("?")[0]);
  await decision.waitFor({ timeout: 40000 });
  ok(await page.locator("#questions, #fix").filter({ hasText: /“lovely”|: lovely in/ }).count() > 0, "the new audit finds the new never-say word");

  await page.setViewportSize({ width: 390, height: 844 });
  for (const url of [page.url(), site, site + "/upload", site + "/brands/atog"]) {
    await page.goto(url);
    await page.waitForLoadState("networkidle");
    ok((await wide()) <= 0, "fits on a phone: " + (new URL(url).pathname.startsWith("/audit") ? "/audit" : new URL(url).pathname));
    if (url.includes("/audit/")) await shot("phone");
  }
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto(result);
  await page.getByRole("button", { name: "Delete the video" }).click();
  await page.getByRole("button", { name: "Yes, delete it" }).click();
  await see("(video deleted)", "delete a video");
  await page.goto(result);
  await see("The video is not here any more", "a deleted video closes the reviews");
  kill(api);
  await page.goto(site);
  await see("The engine is not running", "a stopped engine is explained");
  ok(errors.length === 0, "no errors in the browser " + errors.join(" | "));
  console.log(`${passed} checks passed`);
} catch (e) {
  console.log(String(e?.message ?? e).slice(0, 1500), "\n--- log\n" + logs.join("").slice(-1500));
  if (shots && browser) await browser.contexts()[0]?.pages()[0]?.screenshot({ path: path.join(shots, "fail.png"), fullPage: true }).catch(() => {});
  process.exitCode = 1;
} finally {
  await browser?.close();
  kids.forEach(kill);
  await new Promise((r) => setTimeout(r, 800));
  try { rmSync(folder, { recursive: true, force: true }); } catch {}
}
