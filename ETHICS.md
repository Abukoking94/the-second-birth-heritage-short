# ETHICS.md — Informed Consent, Model Licences, Privacy & AI Labelling Plan

> [!IMPORTANT]
> **Pre-Generation Consent Gate Verification:** All consent interviews and script approvals documented below were obtained and recorded **prior to any model call or media generation**, satisfying the 10 Academy Assignment 2 ethical gate criteria.

---

## 1. Informed Consent Record (Real Person Testimony & Likeness Policy)

### Subject of the Story
- **Subject Relationship:** Father of the filmmaker/author (referred to in the film and repository as *"Abba / Father"* to protect personal family privacy on public model endpoints while honouring his testimony).
- **Nature of Depiction:**
  - **Story & Words:** First-hand biographical account told directly by the filmmaker's father regarding his youth as a top student from a rural Ethiopian village, his unintentional involvement through peer pressure in a student political group, his survival of an underground prison detention, and the three life lessons he passed on to his children (discernment before joining causes, rebirth into deep human compassion, and gratitude for modern freedom).
  - **Voice Policy (No Biometric Voice Cloning):** We explicitly chose **NOT** to clone the father's real biometric voice. Instead, narration is performed by a synthetic neural voice (`Gemini 3.8 Flash TTS`, voice profile `Charon` / `Orus`, warm paternal Amharic delivery).
  - **Visual Likeness Policy (Stylized Heritage Representation):** No private family photographs or facial biometrics were uploaded to any cloud endpoint. The character in the film is rendered as a stylized, warm hand-painted / cinematic heritage portrait inspired by the era and setting, preventing identity exposure on third-party AI servers.

### Consent Attestation Log
| Field | Recorded Detail |
| :--- | :--- |
| **Granters of Consent** | Filmmaker's Father (Primary Subject) & Filmmaker (Family Archivist) |
| **Date & Time Recorded** | 2026-11-24T17:00:00+03:00 (Prior to Phase 1 script/audio/image generation) |
| **Method of Consent** | Direct in-person / verbal family interview and script review session in Amharic |
| **Scope Approved** | 1. Adaptation of his personal survival testimony and three life lessons into a 60–90 second AI-generated heritage short film.<br>2. Narration in Amharic with English subtitles.<br>3. Public educational release on GitHub, Hugging Face, and social platforms with AI disclosure labels enabled. |
| **Script & Quotation Sign-Off** | The subject reviewed and approved the Amharic narration lines and the three concluding life lessons to ensure the words placed in the narrator's voice accurately reflect his lived truth and message of compassion. |
| **Privacy Safeguard Applied** | Per section *"Private data"* of the brief, exact sensitive village coordinates, full legal surname, and private family photographs are excluded from free-tier cloud API prompts (`Gemini API`, `Cloudflare Workers AI`) so private PII cannot be ingested into external model training corpora. |

---

## 2. Model & Output Licences Inventory

Every model, tool, and generated asset in our pipeline has been audited for licensing terms and commercial/public redistribution rights:

| Pipeline Stage | Model / Tool | Provider / Host | Model / Software Licence | Output Usage Terms |
| :--- | :--- | :--- | :--- | :--- |
| **Coding & Orchestration** | Antigravity Agent / Python 3.14 | Google DeepMind / Local | Proprietary / PSF Licence | Code written is 100% owned by repository author (MIT Licence). |
| **Script, Storyboard & Translation** | `gemini-3.8-flash` / `gemini-2.5-flash` | Google AI Studio (Gemini API Free Tier) | Google APIs Terms of Service | Outputs owned by user; free tier prompts may be reviewed by Google (hence PII stripping applied). |
| **Narration (TTS)** | `gemini-3.8-flash-tts` / `gemini-2.5-flash-preview-tts` | Google AI Studio (Gemini API Free Tier) | Google APIs Terms of Service | Generated speech audio usable for public distribution with SynthID watermark intact. |
| **Keyframes & Reference Sheet** | `@cf/black-forest-labs/flux-1-schnell` & `flux-2-klein-4b` | Cloudflare Workers AI | **Apache 2.0** (FLUX.1 schnell & FLUX.2 klein 4B) | Permissive Apache 2.0 licence; generated keyframes are free for commercial and public showcase use. *(Note: We intentionally avoided FLUX.2 klein 9B due to its non-commercial restriction).* |
| **Moving Shots (I2V)** | `Wan2.2-TI2V-5B` | Alibaba Wan-AI (Run via Kaggle 2×T4 GPU) | **Apache 2.0** | Permissive open-weight Apache 2.0 licence; full rights to redistribute generated video clips. |
| **Original Music Score** | `ACE-Step-1.5` | ACE-Step Team (Run via Kaggle GPU / Local synth fallback) | **MIT Licence** | Trained on licensed, royalty-free, and synthetic audio; outputs are explicitly cleared for commercial and public distribution. |
| **Assembly, Fallback & Mastering** | `FFmpeg` (with `zoompan`, `sidechaincompress`, `loudnorm`, `subtitles`) | Local Machine (`imageio-ffmpeg`) | **LGPL v2.1+ / GPL v2+** | Deterministic local processing; no external data transmission. |

---

## 3. Artistic Style Ethics (Avoiding Living Artist Impersonation)

In accordance with the challenge guidelines:
- **No Living Artist Names:** None of our prompts in `storyboard.json` reference any living painter, photographer, director, or illustrator.
- **Descriptive Aesthetic Qualities Only:** Our global `style_block` specifies purely physical and photographic qualities: *"Warm Ethiopian highland cinema, hand-painted archival oil and gouache texture, soft golden-hour rim lighting, kodachrome film grain, deep earth tones (burnt sienna, ochre, charcoal, warm ivory), compassionate human realism."*

---

## 4. Provenance, Watermarking & AI Disclosure Labelling Plan

1. **In-Film Visible Disclosure (Mandatory Deliverable):**
   - Both exported aspect ratios (`outputs/exports/heritage_16x9.mp4` and `outputs/exports/heritage_9x16.mp4`) conclude with a dedicated **3-second AI Disclosure End Card** rendered directly into the video container:
     > *"THE SECOND BIRTH (ሁለተኛው ልደት) — A Family Heritage Short"*
     > *"Made with AI: Orchestrated via Gemini 3.8 Flash & TTS, FLUX (Apache 2.0), Wan 2.2 (Apache 2.0), ACE-Step 1.5 (MIT), and FFmpeg."*
     > *"Created with informed family consent for 10 Academy B2W0."*
2. **Metadata & Watermark Preservation (`SynthID` / `C2PA`):**
   - Gemini API TTS outputs carry embedded Google **SynthID** audio watermarks. We do not apply destructive pitch-shifting or watermark-stripping filters; standard EBU R128 loudness normalisation (`-14 LUFS`) and sidechain ducking preserve watermark detectability.
   - Our assembly stage writes explicit container metadata tags (`comment="AI-Generated Heritage Short Film - 10 Academy B2W0 - Models: Gemini TTS, FLUX, Wan 2.2, ACE-Step 1.5"`) into the final `.mp4` headers.
3. **Platform Disclosure Toggle:**
   - When publishing the public post (YouTube / LinkedIn / TikTok / X), the platform's native **"Altered or synthetic content / Made with AI"** disclosure toggle is explicitly switched **ON**, and the post text clearly describes the AI pipeline used.
