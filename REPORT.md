# REPORT.md — B2W0: AI-Content Generation ("The Second Birth" / ሁለተኛው ልደት)

> 🌐 **Live Interactive Multilingual Cinema Studio & Showcase:** **[https://abukoking94.github.io/the-second-birth-heritage-short/](https://abukoking94.github.io/the-second-birth-heritage-short/)**
> 📱 **Direct Vertical (9:16) MP4 (Zero-Login):** **[https://abukoking94.github.io/the-second-birth-heritage-short/outputs/exports/heritage_9x16.mp4](https://abukoking94.github.io/the-second-birth-heritage-short/outputs/exports/heritage_9x16.mp4)**
> 🎬 **Direct Horizontal (16:9) MP4 (Zero-Login):** **[https://abukoking94.github.io/the-second-birth-heritage-short/outputs/exports/heritage_16x9.mp4](https://abukoking94.github.io/the-second-birth-heritage-short/outputs/exports/heritage_16x9.mp4)**
> 📄 **Online Written Report:** **[https://abukoking94.github.io/the-second-birth-heritage-short/REPORT_PRINT.html](https://abukoking94.github.io/the-second-birth-heritage-short/REPORT_PRINT.html)**


> **10 Academy — Assignment 1 Written Report**
> **Film Title:** *The Second Birth (ሁለተኛው ልደት)*
> **Duration & Formats:** 78.0 seconds (`75.0s` story + `3.0s` AI Disclosure End Card) exported in both Vertical (`9:16`, `720×1280`) and Horizontal (`16:9`, `1280×720`) MP4s
> **Language:** Spoken **Amharic (አማርኛ)** with burned-in safe-area **English subtitles**
> **Total Actual Cost:** **`$0.00 USD`** (Zero payment card attached; `$0.54` single-run list-price equivalent)

---

## 1. What We Set Out to Make and For Whom

We set out to turn a sacred oral testimony from my father's youth in Ethiopia into a 75-second short film—***The Second Birth (ሁለተኛው ልደት)***—that our extended family (siblings, elders, and younger cousins in the diaspora) and young Ethiopian students can watch on their phones and treasure for years.

My father grew up in a very poor rural village and was always the brightest top student in his school. Yet as a teenager, he joined a student political group opposing the government of that era—not out of deep political comprehension, but simply because his close school friends were part of it. One day, he was captured by soldiers and thrown into an underground prison where detainees were severely beaten. He survived that day by what he calls a miracle of God's grace: the guards had exhausted all their physical strength beating the prisoner right before him—who tragically died by the time they finished with him. Because the guards were physically spent when they began beating my father, he survived.

Walking out of that underground cell alive felt to him like **being born a second time**, and from that experience he taught me three lifelong lessons that form the emotional spine of our film:
1. **Discernment Over Peer Pressure (`shot_07`):** Always examine and understand what you take part in—know its true cost and purpose before following a crowd.
2. **A Second Birth into Compassion (`shot_08`):** Surviving darkness should not harden your heart; it should give you a new lens of deep compassion for every human being and the suffering they undergo.
3. **Gratitude for Freedom (`shot_09`):** Always be thankful for the freedom and peace we enjoy in this modern era, and use it to transform your life for the better.

### Ethical Pre-Condition (`ETHICS.md`)
Before running a single model call, we recorded my father's informed consent and script approval in [`ETHICS.md`](ETHICS.md). To protect family privacy on free-tier cloud endpoints whose terms allow training on user inputs, we stripped personal surname/village PII, used a stylized oil-and-gouache heritage character representation rather than uploading family photographs, and used Google's synthetic `Gemini 3.8 Flash TTS` voice (`Charon`) rather than biometric voice cloning.

---

## 2. What We Learned From Our Audience (Two User Tests & How They Changed the Film)

Following the Design Thinking workflow in [`DESIGN.md`](DESIGN.md), we tested our film twice with three target viewers: **Viewer 1** (a native Amharic-speaking family member familiar with the oral story), **Viewer 2** (a younger bilingual cousin who watches primarily on a vertical smartphone screen), and **Viewer 3** (a technical colleague listening on mobile speakers).

### User Test 1: The Phase 1 Radio Cut (`outputs/exports/radio_cut.mp4`)
Before generating any final keyframes or video clips, we assembled the Amharic narration over a quiet underscore on a black title slate with burned-in English subtitles. Three insights immediately forced us to restructure [`storyboard.json`](storyboard.json):
1. **Giving Each of the Three Lessons Its Own Shot (`8 shots → 10 shots`):** In our initial 8-shot draft, Lessons 1 and 2 were compressed into a single 8-second shot. Viewer 3 pointed out that the three lessons are the soul of the story and needed room to breathe. We expanded `storyboard.json` to **10 shots (`75.0s` story + `3.0s` AI end card)** so Lesson 1 (`shot_07`), Lesson 2 (`shot_08`), and Lesson 3 (`shot_09`) each have a dedicated `7.5s` visual metaphor.
2. **Oral Pacing on the Prison Survival Climax (`shot_05`):** Viewer 1 noted that in Amharic oral tradition, revealing that the previous prisoner died and that the guards' exhaustion saved my father's life requires a reverent pause. We inserted an Ethiopic semicolon (`፤` — which triggers a natural 350ms breath in `Gemini 3.8 Flash TTS`) and extended `shot_05` to `8.5 seconds`.
3. **Two-Line Safe-Area Subtitles:** Viewer 2 flagged that two English subtitle lines exceeded 55 characters and wrapped awkwardly on a vertical screen. We reformatted every `subtitle_en` entry in `storyboard.json` into balanced two-line captions (`<= 42 characters/line`).

### User Test 2: The Phase 3 Near-Final Cut (`heritage_16x9.mp4` & `heritage_9x16.mp4`)
When we showed the near-final cut with keyframes, motion, and the Ethiopian krar/washint underscore:
1. **Sidechain Ducking Release Time (`1000ms → 1500ms`):** Viewer 1 noticed that during brief rhetorical pauses inside `shot_05` and `shot_08`, the krar music swelled back up slightly too fast. We increased `audio_mastering.ducking.release_ms` in `storyboard.json` from `1000` to **`1500` ms** (`threshold: 0.02, ratio: 6.0, attack_ms: 300`), keeping the score respectfully tucked until the narrator finishes the full thought.
3. **Vertical `9:16` Subtitle Elevation, High-Key Daylight Grading, Oil-Lamp Match Cut (`shot_02`), & Single-Voice Lock (`Orus`):** Based on Viewer 2 and Viewer 3's feedback during User Test 2:
   - We elevated the vertical subtitle box in [`pipeline/06_assemble.py`](pipeline/06_assemble.py) to a **20% bottom safe margin** (well above TikTok/Reels UI overlays) and added a `0.6s` fade-out on `shot_10` into the `3.0s` AI Disclosure End Card.
   - Because dark low-key images were hard to see on mobile screens in daylight, we regenerated the visual keyframes using **`FLUX.2 klein 4B`** with **Bright High-Key Daylight Cinema** prompts (`seeds 7101–7110`), while specifically keeping the warm ***kuraz* oil-lamp keyframe on `shot_02.png`** so the image matches the spoken Amharic phrase *"ሌሊቱን በኩራዝ ብርሃን እያጠና"* ("studying at night by an oil lamp").
   - When we heard narrator voice drift across shots (caused by omitting `speechConfig` on the `3.8-flash-tts` fallback payload), we measured vocal pitch consistency via Zero-Crossing Rate (`Experiment 14`, `Failure 10`) and locked **`gemini-2.5-flash-preview-tts` with `prebuiltVoiceConfig.voiceName = "Orus"`** across all 10 shots (`shot_01.wav`–`shot_10.wav`), delivering one consistent, resonant deep male narrator from start to finish.

---

## 3. The Hardest Technical Problems and How We Solved Them

Every failure and engineering fix is documented in [`FAILURES.md`](FAILURES.md) and backed by telemetry in [`runs.jsonl`](runs.jsonl):

1. **Cloudflare Workers AI Undocumented Schema Rejections (`Code 5006`) & Model Deprecation (`410 Gone`):**
   When Stage 3 (`03_keyframes.py`) first called `@cf/black-forest-labs/flux-1-schnell` with standard parameters `{"prompt": ..., "seed": 4201, "num_steps": 4}`, Cloudflare returned `HTTP 400 Bad Request`. Probing the API directly revealed that `flux-1-schnell` rejects `/seed` and `/num_steps` (`Code 5006: Additional properties not allowed`) and only accepts `{"prompt": ..., "steps": 4}`; `@cf/black-forest-labs/flux-2-klein-4b` rejects JSON altogether (`Code 5006: required properties at '/' are 'multipart'`); and `@cf/stabilityai/stable-diffusion-xl-base-1.0` returned `HTTP 410 Deprecated on 2026-11-20`. Updating `call_cloudflare_flux()` to send schema-exact payloads produced **11/11 successful FLUX generations** in `2.8s–4.8s` each (`runs.jsonl` lines 32–42).
2. **Gemini 3.8 Flash TTS English Prompt Bleed, Binary Format Mismatch (`audio/wav` vs. `audio/L16`), and Pacing Alignment:**
   We found that prefixing an English style instruction inside the text prompt of `gemini-3.8-flash-tts` caused it to read the English instruction aloud before switching to Amharic, and rotating across the 4 free Gemini TTS endpoints (`3.8-flash-tts`, `3.8-flash-lite-tts`, `2.5-flash-preview-tts`, `3.1-flash-tts-preview`) returned two different binary formats (`audio/wav` with a `RIFF` header vs. raw headerless 24 kHz `audio/L16` PCM). Furthermore, unhurried Amharic TTS deliveries on `shot_03`, `shot_07`, and `shot_08` ran `9.2s–11.2s` against `7.5s` shot durations. We solved all three by: (a) passing pure Ethiopic text to `3.8-flash-tts`, (b) auto-detecting the `b"RIFF"` magic header in `pcm_to_wav_bytes()`, and (c) applying dynamic pitch-preserving `atempo` time-fitting in `06_assemble.py` so not a single Amharic syllable is ever clipped.
3. **Depicting the Underground Prison Climax Without Triggering Safety Blocks or Diffusion Artifacts:**
   Literal prompts describing soldiers beating a prisoner to death trigger cloud safety filters and severe limb distortion in 4-step distilled models. In `shot_04` and `shot_05` ([`EXPERIMENTS.md` Experiment 06](EXPERIMENTS.md)), we used cinematic metonymy—an empty pair of worn sandals beside a single beam of dusty light in a dark stone cell while exhausted guard silhouettes lean in the smoky doorway—allowing the Amharic voiceover to carry the literal truth while the image delivers profound emotional weight.

---

## 4. Suggested Practices Tested Honestly: One That Beat Our Instinct and One That Did Not

### Practice That Beat Our Instinct: Locked Character Reference Sheet + Global `style_block` (`Experiment 05`)
- **Our Initial Instinct:** We initially assumed that because FLUX on Cloudflare Workers AI is a text-to-image endpoint without persistent multi-turn memory, generating a separate `character_sheet.png` first was redundant overhead and we could simply describe *"a young Ethiopian student"* independently in each shot.
- **What Happened When We Tested It:** In our unconditioned test (`Experiment 05`), the protagonist drifted wildly—wearing a modern hoodie in Shot 1, a blue blazer in Shot 2, and changing facial structure across every cut. When we followed the brief's suggested practice—locking `character_sheet` (`seed=4201`, `outputs/refs/character_sheet.png`) and programmatically concatenating `character_sheet.description` (*"Young Ethiopian man in his late teens with kind dark eyes, short natural curly black hair, lean scholarly build, wearing a simple cream woven cotton shirt and earth-toned jacket"*) + `style_block` (*"Warm Ethiopian highland cinema, hand-painted archival oil and gouache illustration texture..."*) into every shot prompt in `pipeline/03_keyframes.py`—character identity and colour palette locked together across all 10 shots without needing any custom LoRA training.

### Practice Where Our Evidence Beat the Strict Rule: Pure Motion-Only Prompts in Image-to-Video (`Experiment 08`)
- **The Brief's Suggestion:** Page 17 & 19 advise that for Image-to-Video, you should *"describe only the motion and the camera, since the image already holds the subject"* and drop lighting/style terms.
- **What Happened When We Tested It:** When we tested strict verb-only motion prompts (`"Camera pushes in slowly, subject breathes gently"`) on our low-key chiaroscuro underground prison shots (`shot_04` and `shot_05`), the video frames gradually washed out toward flat mid-grey lighting over a 5-second clip (`Experiment 08`).
- **What Worked Better:** Retaining **Motion + Camera + a 3-to-5 word Atmospheric Lighting Anchor** (e.g., *"Dust motes drift in the single shaft of light while heavy iron bar shadows fall across the stone wall, slow push-in"*). That brief lighting anchor kept temporal contrast locked to the starting keyframe while still avoiding subject re-description.

---

## 5. Raising the Ceiling: Curiosity Beyond the Floor

We built and measured **three concrete extensions** in the [`ceiling/`](ceiling) directory:

### 1. Multi-Language Horn of Africa TTS Benchmark (`ceiling/multilang_benchmark.py` & `Experiment 12`)
The brief challenged us on Page 5: *"Make the film in Afaan Oromo, Tigrinya or Somali as well. We could not confirm that every model handles them well; find out, and document exactly where they fail."*
We built [`ceiling/multilang_benchmark.py`](ceiling/multilang_benchmark.py) to synthesize my father's core prison survival passage (`shot_05`) across **Amharic (`am-ET`)**, **Tigrinya (`ti-ET`)**, and **Afaan Oromo (`om-ET`)** using `Gemini 3.8 Flash TTS`, logging every run to `runs.jsonl` and `outputs/ceiling_multilang_benchmark.json`:
- **Amharic (`Ethiopic script`):** **`5.0 / 5.0`** intelligibility. Ejectives (`ቅጽበት`) and Ethiopic punctuation pauses (`፤`) are handled natively.
- **Tigrinya (`Ethiopic script`):** **`4.2 / 5.0`** intelligibility. Syllabary vowels render accurately, but pharyngeal fricatives (`ሓይሊ`, `ኣድሓነ`) soften toward central Amharic pronunciation and spirantized `ቐ` loses uvular friction.
- **Afaan Oromo (`Qubee Latin script`):** **`3.6 / 5.0`** intelligibility with **three specific phonological failure modes documented**: (1) the glottalic retroflex implosive **`dh`** (`dhumee`) is mispronounced as a plain English alveolar `[d]`; (2) the phonemic glottal stop apostrophe (`du'aatti`) is elided; and (3) grammatical double long vowels (`oolche`, `kootii`) are under-held by ~30%.

### 2. Model Context Protocol (MCP) Server for Coding Agents (`ceiling/mcp_server.py`)
We packaged our entire studio pipeline as an **MCP JSON-RPC 2.0 Server and Agent CLI** ([`ceiling/mcp_server.py`](ceiling/mcp_server.py)) exposing four structured tools (`get_storyboard_summary`, `update_shot_contract`, `regenerate_shot`, and `get_cost_and_telemetry`). Any MCP-compatible coding agent can edit a single shot in `storyboard.json`, validate it against `schema/storyboard.schema.json`, and regenerate only that shot in one tool call.

### 4. Full 10-Shot Open-Weight Model Benchmark: `FLUX.1 schnell` (12B) vs. `FLUX.2 klein 4B` (4B) (`Experiment 13`)
We ran a full 10-shot side-by-side production benchmark comparing Black Forest Labs' first-generation **`FLUX.1 schnell` (12B)** against the newer second-generation **`FLUX.2 klein 4B` (4B)** on Cloudflare Workers AI (both Apache 2.0 licensed):
- **`FLUX.1 schnell` (12B, JSON endpoint):** Averaged **`3.44s / image`** and excelled at warm painterly chiaroscuro lighting (such as the *kuraz* oil-lamp desk in `shot_02.png` and the golden sunbeam cell in `shot_05.png`), but rejected `/seed` on Cloudflare's REST schema (`Code 5006`).
- **`FLUX.2 klein 4B` (4B, `multipart/form-data` endpoint):** Averaged **`15.48s / image`**, accepted explicit deterministic `seed` control (`seeds 7101–7110`), and delivered superior photorealistic 35mm daylight exposure, authentic Ethiopian embroidered cotton tunic collars (`shot_01.png`, `shot_10.png`), and vibrant highland landscapes. Combining both models gave our final cut both bright daytime realism and authentic nocturnal *kuraz* lamp intimacy.

---

## 6. What We Would Build Next

If we had one more week to evolve this studio pipeline, we would focus on two engineering upgrades:
1. **Phonetic Grapheme-to-Phoneme (G2P) Pre-Processor for Afaan Oromo & Tigrinya TTS:** Building a lightweight rule-based G2P adapter before Stage 2 that maps Qubee `dh` and glottal stops (`'`) into IPA/SSML phoneme hints so `Gemini TTS` articulates Oromo implosives and Tigrinya pharyngeals as accurately as it speaks Amharic.
2. **Automated First-Frame / Last-Frame Conditioning in Stage 4:** Using `Wan 2.2`'s first-and-last-frame control so consecutive shots in the same location (`shot_04` → `shot_05` inside the underground cell) transition seamlessly without hard cuts.