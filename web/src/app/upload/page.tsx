"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, Choose, FileIn, Note, Panel, TextIn } from "@/components/ui";
import { AllowGoogle } from "@/components/google";
import { type Brand, call, type Health, wrong } from "@/lib/api";
import { useLoad } from "@/lib/use";

const IDK: [string, string] = ["unknown", "I don't know"];
const YES_NO: [string, string][] = [["", "I don't know"], ["yes", "Yes"], ["no", "No"]];
type Ask = [string, string, string?];
const MUSIC: Ask[] = [        // the engine compares these
  ["track", "Track name and artist"], ["came_from", "Where did the music come from?", "For example: Instagram library, Artlist, own recording"],
  ["licence_holder", "Who has the licence?", "Does it name this brand and campaign?"], ["platforms_and_countries", "Which platforms and countries are allowed?", "For example: Instagram and YouTube, India"],
  ["dates", "Start and end date", "Write them like 2026-12-01 to 2027-01-31"],
];
const MORE: Ask[] = [         // only saved, for the person who checks the licence
  ["covers_recording_and_song", "Does the licence cover the recording and the song?"], ["editing_and_credit", "May it be edited? Is a credit needed?"],
  ["made_with_ai", "Was it made with AI? Which tool?"], ["other_voices", "Voices of other people, or sound from TV, films or games?"],
];
const DOCS = ".pdf,.png,.jpg,.jpeg,.docx,.txt";
const split = (t: string) => t.split(/[\s,]+/).filter(Boolean);

export default function Upload() {
  const router = useRouter();
  const brands = useLoad<{ id: string; name: string }[]>("/brands");
  const [brandId, setBrand] = useState("");
  const brand = useLoad<Brand>(brandId ? `/brands/${brandId}` : null);
  const [video, setVideo] = useState<File | null>(null);
  const [f, setF] = useState<Record<string, string>>({ state: "", brief: "", platform: "unknown", country: "IN", format: "unknown", product: "", audience: "", deal: "unknown", boosted: "", label: "", caption: "", hashtags: "", tags: "", language: "en", post_link: "" });
  const [music, setMusic] = useState<Record<string, string>>({ has_music: "" });
  const health = useLoad<Health>("/health"), gemini = health.data?.story_ai === "gemini";
  const [outside, setOutside] = useState(false);
  const [details, setDetails] = useState("");        // "yes", "ask" or not chosen
  const [proof, setProof] = useState<Record<string, File[]>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const put = (k: string) => (v: string) => setF((old) => ({ ...old, [k]: v }));
  const products = [...new Set([...(brand.data?.facts ?? []).map((x) => x.product), ...(brand.data?.briefs ?? []).flatMap((b) => b.products)].filter((p) => p !== "all"))];
  const hasDetails = music.has_music === "yes" && details === "yes", paidAsked = f.boosted !== "no";
  // Only answers that can be seen on the page are sent.
  const musicSent = hasDetails ? { ...music, paid_use: paidAsked ? music.paid_use ?? "" : "" } : { has_music: music.has_music };
  const musicField = ([k, label, hint]: Ask) => <TextIn key={k} label={label} hint={hint} value={music[k] ?? ""} set={(v) => setMusic((o) => ({ ...o, [k]: v }))} />;
  const seconds = (v: string) => (v === "yes" ? true : v === "no" ? false : null);

  async function start(e: React.FormEvent) {
    e.preventDefault();
    if (!brandId || !video || !f.state) return setError("Choose the brand, the video, and if it is a draft or already published.");
    if (video.size > 200 * 1024 * 1024) return setError("The video is larger than 200 MB.");
    setBusy(true);
    setError("");
    const languages = f.language === "en" ? ["en"] : f.language.split("+");
    const form = {
      state: f.state, speech_languages: languages, text_languages: languages, platform: f.platform, country: f.country, format: f.format,
      product: f.product.trim() || "unknown", audience: f.audience.trim() || "unknown", ...(gemini ? { outside_ok: outside } : {}), deal: f.deal, boosted: seconds(f.boosted), platform_label_on: seconds(f.label),
      caption: f.caption.trim() || null, hashtags: split(f.hashtags), tags: split(f.tags), post_link: f.post_link.trim() || null,
      music: Object.fromEntries(Object.entries(musicSent).filter(([, v]) => v.trim()).map(([k, v]) => [k, v.trim()])),
    };
    const body = new FormData();
    body.append("video", video);
    body.append("brand", brandId);
    body.append("brief", f.brief);
    body.append("form", JSON.stringify(form));
    for (const [kind, files] of Object.entries(proof)) if (kind !== "music_files" || hasDetails) files.forEach((x) => body.append(kind, x));
    try {
      const answer = await call<{ audit_id: string; saved_result: boolean }>("/audits", { method: "POST", body });
      router.push(`/audit/${answer.audit_id}${answer.saved_result ? "?saved=1" : ""}`);
    } catch (problem) {
      setError(wrong(problem));
      setBusy(false);
    }
  }

  return (
    <form onSubmit={start} onChange={() => error && setError("")} className="mx-auto max-w-3xl space-y-4">
      <h1>Check a video</h1>
      <p className="text-soft">Only the first three answers are needed. More answers mean fewer open questions in the result.</p>
      {brands.error && <Note kind="stop">{brands.error}</Note>}
      <Panel title="1. The video">
        <div className="grid gap-4 sm:grid-cols-2">
          <Choose label="Brand (needed)" value={brandId} set={(v) => { setBrand(v); setF((o) => ({ ...o, brief: "", product: "" })); }} options={[["", "Choose a brand"], ...(brands.data ?? []).map((b): [string, string] => [b.id, b.name])]} />
          <Choose label="Draft or published? (needed)" value={f.state} set={put("state")} options={[["", "Choose"], ["draft", "Draft, not posted yet"], ["published", "Already published"]]} />
          <div className="sm:col-span-2"><FileIn label="Video file (needed)" hint="MP4 or MOV, up to 2 minutes and 200 MB" accept=".mp4,.mov" onPick={(x) => setVideo(x[0] ?? null)} /></div>
        </div>
      </Panel>
      <Panel title="2. The campaign">
        <div className="grid gap-4 sm:grid-cols-2">
          <Choose label="Brief" hint={brandId && brand.data && !brand.data.briefs.length ? "This brand has no saved brief." : undefined} value={f.brief}
            set={(v) => setF((o) => ({ ...o, brief: v, product: o.product || (brand.data?.briefs.find((b) => b.id === v)?.products[0] ?? "") }))}
            options={[["", "No brief"], ...(brand.data?.briefs ?? []).map((b): [string, string] => [b.id, b.name + (b.status === "sample" ? " (sample)" : "")])]} />
          <TextIn label="Product" hint="Leave it empty if you don't know" value={f.product} set={put("product")} list="products" />
          <datalist id="products">{products.map((p) => <option key={p} value={p} />)}</datalist>
          <div className="sm:col-span-2"><TextIn label="Who is this video for?" hint="For example: working women, 25 to 35, who buy light daily jewellery. AI uses it to tell if the video suits them." value={f.audience} set={put("audience")} /></div>
          <Choose label="Platform" value={f.platform} set={put("platform")} options={[IDK, ["instagram", "Instagram"], ["youtube", "YouTube"], ["facebook", "Facebook"], ["tiktok", "TikTok"]]} />
          <Choose label="Type of post" value={f.format} set={put("format")} options={[IDK, ["reel", "Reel or Short"], ["story", "Story"], ["long_video", "Long video"]]} />
          <Choose label="Country" value={f.country} set={put("country")} options={[["IN", "India"], ["US", "United States"], ["GB", "United Kingdom"], IDK]} />
          <Choose label="Language of the video" hint={f.language === "en" ? undefined : "The tool reads only English today. A person must check the other words."} value={f.language} set={put("language")}
            options={[["en", "English"], ["hi", "Hindi"], ["hi+en", "Hindi and English"], ["te", "Telugu"], ["te+en", "Telugu and English"]]} />
          <Choose label="What did the creator get?" value={f.deal} set={put("deal")} options={[IDK, ["paid", "Money"], ["gifted", "A free product"], ["commission", "Commission"], ["staff_or_family", "Works for the brand, or family"], ["none", "Nothing"]]} />
          <Choose label="Will it be a paid ad (boosted)?" value={f.boosted} set={put("boosted")} options={YES_NO} />
          <Choose label="Is the platform's paid label on?" value={f.label} set={put("label")} options={YES_NO} />
          {f.state === "published" && <TextIn label="Link to the post" value={f.post_link} set={put("post_link")} />}
          <div className="sm:col-span-2"><TextIn label="Caption" rows={3} value={f.caption} set={put("caption")} /></div>
          <TextIn label="Hashtags" value={f.hashtags} set={put("hashtags")} placeholder="#brand #ad" />
          <TextIn label="Tagged accounts" value={f.tags} set={put("tags")} placeholder="@brand" />
        </div>
      </Panel>
      <Panel title="3. Music">
        <div className="space-y-4">
          <Choose label="Is there music in the video?" hint="Also singing, sound effects, and music that will be added in the app later" value={music.has_music} set={(v) => setMusic((o) => ({ ...o, has_music: v }))} options={YES_NO} />
          {music.has_music === "yes" && <Choose label="Do you have the licence details?" hint="The licence is the permission to use the music. The creator usually has it." value={details} set={setDetails}
            options={[["", "Choose"], ["yes", "Yes, I have them"], ["ask", "Not yet, I will ask the creator"]]} />}
          {hasDetails && <>
            <p className="text-sm text-soft">Fill in what you know. An empty answer becomes a question in the result.</p>
            <div className="grid gap-4 sm:grid-cols-2">
              {MUSIC.map(musicField)}
              {paidAsked && <Choose label="Is it allowed in paid ads?" value={music.paid_use ?? ""} set={(v) => setMusic((o) => ({ ...o, paid_use: v }))} options={YES_NO} />}
              <FileIn label="Licence file" hint="PDF, picture, DOCX or TXT. The tool does not read it. A person must open it." accept={DOCS} many onPick={(x) => setProof((o) => ({ ...o, music_files: x }))} />
            </div>
            <details><summary className="text-sm">More details (not needed)</summary><div className="mt-3 grid gap-4 sm:grid-cols-2">{MORE.map(musicField)}</div></details></>}
          {music.has_music === "yes" && details === "ask" && <AskCreator brand={brands.data?.find((b) => b.id === brandId)?.name ?? ""} paid={paidAsked} />}
        </div>
      </Panel>
      <Panel title="4. Proof for claims">
        <FileIn label="Files (not needed)" hint="Only if the video makes a claim, such as “tested” or “certified”. For example, a test report. The tool does not read it. A person must open it." accept={DOCS} many onPick={(x) => setProof((o) => ({ ...o, claim_files: x }))} />
      </Panel>
      {gemini && <AllowGoogle title="5. Google Gemini" hasKey={health.data?.gemini_key} checked={outside} set={setOutside} />}
      {error && <Note kind="stop">{error}</Note>}
      <Button type="submit" look="main" busy={busy} className="px-5 py-2.5 text-base">{busy ? "Uploading…" : "Start the check"}</Button>
    </form>
  );
}

/** "Not yet": nothing to fill in. The music question stays open in the result, so it is never a pass. */
function AskCreator({ brand, paid }: { brand: string; paid: boolean }) {
  const [said, setSaid] = useState("");
  const text = ["Hi! Please send us the details of the music in your video:", "- Track name and artist", "- Where you got it (for example, Instagram library or Artlist)",
    `- Who has the licence, and if it covers ${brand || "this brand"}`, "- Which platforms and countries it covers", "- Start and end date", ...(paid ? ["- If it may be used in paid ads"] : []),
    "- The licence file, if you have one", "", "If you do not have permission for this music, please tell us before you post."].join("\n");
  const copy = () => navigator.clipboard.writeText(text).then(() => setSaid("Copied."), () => setSaid("Copying did not work. Select the text and press Ctrl+C."));
  return (
    <div className="rounded-md border border-line bg-page p-3">
      <p><b>You can start the check now.</b> The music question stays open in the result until you answer it.</p>
      <p className="mt-2 text-sm text-soft">A message that you can send to the creator:</p>
      <pre className="mt-1 whitespace-pre-wrap rounded-md border border-line bg-panel p-3 font-sans text-sm">{text}</pre>
      <div className="mt-2 flex items-center gap-3"><Button onClick={copy}>Copy the message</Button><span role="status" className="text-sm">{said}</span></div>
    </div>);
}
