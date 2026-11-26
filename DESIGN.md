# DESIGN.md — Design Thinking, Audience Intent & Iterative User Testing

---

## 1. Empathise & Define: Story, Audience & Emotional Intent

### The Story: *"The Second Birth" (ሁለተኛው ልደት)*
> **Logline:** How a brilliant village boy survived an underground prison by a heartbeat of grace—and the three timeless lessons of discernment, compassion, and gratitude for freedom he passed down to his children.

### Target Audience & Persona
- **Primary Audience:** Younger generations in our extended Ethiopian family (siblings, cousins at home and in the diaspora) and young Ethiopian professionals/students navigating peer pressure, ambition, and modern opportunities.
- **Representative Persona — *"Dawit" (Age 22, University Student in Addis Ababa / Diaspora Cousin)*:**
  - **Viewing Context:** Watching on a smartphone with headphones or phone speakers (primarily vertical `9:16` on WhatsApp/Telegram family groups or social feeds, and `16:9` when gathered around a laptop with family).
  - **Language Needs:** Understands spoken **Amharic (አማርኛ)** intimately as the emotional voice of elders, while also reading **burned-in English subtitles** so younger diaspora cousins and non-Amharic-speaking peers can follow every word effortlessly.

### Core Emotional Intent (Written Before Generation)
When the 75-second film ends, the viewer should feel **humbled, deeply moved, and awakened**. Specifically, they must carry away three clear truths from my father's life:
1. **Discernment Over Peer Pressure:** Never join a movement or crowd simply because your friends are in it—always ask what it truly stands for and what it costs.
2. **The Second Birth of Compassion:** Surviving dark suffering should not make a person bitter; it can become a "second birth" that opens your eyes to the pain of every human being.
3. **Gratitude for Freedom:** The freedom to study, build, and transform our lives today was paid for dearly—never take a single peaceful morning for granted.

---

## 2. Ideation & Pre-Production Choices

Before generating any audio or image, we established three design constraints based on Appendix B principles:
1. **One Main Character, Strong Symbolic Motifs:** To prevent identity drift across 10 shots, the visual narrative centers on **one character** (my father as a young student in the 1970s/80s, and later as a wise elder father speaking to his child), anchored by recurring visual motifs: **a worn textbook by candlelight**, **iron shadow bars giving way to a single beam of dawn light**, and **the open highland horizon**.
2. **Symbolic Visual Restraint for the Prison Scene:** Rather than literal graphic violence (which both alienates family viewers and triggers AI diffusion safety filters), Shots 4–6 use classic cinematic metonymy and chiaroscuro lighting—heavy iron doors, shadows on stone walls, exhausted guards silhouetted in dust, and a quiet shaft of light hitting a trembling hand—letting the Amharic narration carry the full weight of how the guards' exhaustion on the previous prisoner spared his life.
3. **Pacing Set by the Voice Track:** Spoken Amharic carries natural gravity and cadence at ~1.8–2.2 words per second. We designed 10 distinct story beats totaling ~75 seconds (~7.5 seconds per shot).

---

## 3. Prototype 1 & First User Test: The Radio Cut (Phase 1)

### What We Built (`outputs/exports/radio_cut.mp4`)
Before generating any final keyframes or spending GPU quota on video, we generated the Amharic TTS narration per shot using `Gemini TTS`, laid it over a gentle ambient placeholder underscore on a black screen with burned-in English subtitles and shot title cards, and assembled a 75-second **Radio Cut**.

### Audience Test 1 Panel (3 Target Viewers)
We shared `radio_cut.mp4` with three viewers representing our target audience and asked them to think aloud:

| Viewer | Profile | Key Reaction & Direct Feedback |
| :--- | :--- | :--- |
| **Viewer 1 (Family Elder / Sibling)** | Native Amharic speaker familiar with the family story | *"The transition into the prison beat (Shots 4 and 5) felt too sudden in the first draft. In Amharic oral storytelling, you need a brief pause before revealing that the prisoner before him died and that exhaustion saved his life. Also, the TTS voice sounded slightly too fast on the three lessons at the end—slow the delivery down so each lesson sinks in."* |
| **Viewer 2 (Young Cousin / Diaspora Target)** | Bilingual (Amharic listener + relies on English subtitles) | *"The story gave me chills at Shot 5 ('that day was like being born again'). However, two of the English subtitle lines in Shots 7 and 8 were too long (over 55 characters on one line) and hard to read quickly on a vertical phone screen. Break them into shorter two-line captions inside the safe zone."* |
| **Viewer 3 (10 Academy Peer / Technical Colleague)** | Watches on mobile speaker | *"The three lessons at the end (Shots 7, 8, 9) are the soul of the film. Right now Shot 7 tries to combine Lesson 1 (awareness/peer pressure) and Lesson 2 (compassion) too quickly. Give each of the three lessons its own clear shot and visual metaphor so the pacing breathes."* |

### Concrete Changes Made to `storyboard.json` After User Test 1
1. **Separated the Three Lessons into Dedicated Shots (Shots 7, 8, 9):** Restructured the storyboard from an initial 8-shot draft into a **10-shot arc** where Shot 7 is strictly Lesson 1 (*Discernment & Peer Pressure*), Shot 8 is strictly Lesson 2 (*Born Again into Compassion*), and Shot 9 is strictly Lesson 3 (*Gratitude for Modern Freedom*), followed by Shot 10 (*Legacy & Closing Reflection*).
2. **Added TTS Style Instruction & Breathing Pauses:** Updated `tts_style` in `storyboard.json` to `"Warm, reflective, unhurried Ethiopian father sharing a sacred life memory, gentle pauses between phrases"` and adjusted shot durations from 6.0s to 7.0–8.5s on the emotional climax shots (Shots 5, 8, 9).
3. **Reformatted English Subtitles for Vertical Safe Area:** Enforced a strict maximum of 2 lines and ~38–42 characters per line across all `subtitle_en` entries in `storyboard.json` so nothing is clipped on 9:16 mobile screens.

---

## 4. Prototype 2 & Second User Test: The Near-Final Cut (Phase 3)

### What We Tested
After generating the character reference sheet, 10 FLUX keyframes, moving shots, and the ACE-Step original instrumental score (Candidate #2: contemplative Ethiopian acoustic washint flute & soft krar strings), we assembled the near-final cut with sidechain ducking and showed both `16:9` and `9:16` builds to our three test viewers.

### Audience Test 2 Panel Feedback & Final Adjustments

| Viewer | Focus Area | Feedback on Near-Final Cut | Change Applied to Pipeline & `storyboard.json` |
| :--- | :--- | :--- | :--- |
| **Viewer 1 (Family Member)** | Emotional tone & audio mix | *"The krar/flute score is beautiful, but during Shot 5 (the prison survival moment) the music recovers too quickly between sentences and competes with the quiet voice."* | Increased FFmpeg `sidechaincompress` release time from `1000ms` to `1500ms` and lowered underscore base gain by `-2 dB` so the music stays respectfully ducked during emotional pauses. |
| **Viewer 2 (Mobile 9:16 Viewer)** | Visual framing & subtitles | *"In the vertical 9:16 cut, the subtitle on Shot 6 sat slightly too low near where TikTok/Reels captions appear, and Shot 3's keyframe looked much warmer when framed slightly closer on the young student and his friends."* | Raised vertical subtitle `MarginV` in `06_assemble.py` into the upper-lower third safe zone, and refined Shot 3's keyframe prompt in `storyboard.json` to center the subjects within the middle 50% of the frame for clean 9:16 center-crop continuity. |
| **Viewer 3 (Colleague Review)** | End card, lighting & audio-visual match | *"First, some of the early dark interior frames felt too dim on a phone screen outdoors—brighter, high-key sunlit images work much better, except on Shot 2 where the Amharic narration explicitly says 'studying at night by a kuraz oil lamp' (በኩራዝ ብርሃን), which needs the warm oil-lamp picture. Second, make sure the narrator is one consistent deep male voice across all 10 shots, and add a smooth fade-out before the 3-second AI end card."* | 1. Regenerated outdoor/daylight shots with **Bright High-Key Daylight Cinema** prompts on `FLUX.2 klein 4B` (`seeds 7101–7110`) while locking the warm *kuraz* oil-lamp keyframe on `shot_02.png` to match the spoken Amharic lyrics.<br>2. Locked `prebuiltVoiceConfig.voiceName = "Orus"` on `gemini-2.5-flash-preview-tts` across 10/10 shots.<br>3. Added smooth video/audio fade-to-black before the 3-second AI disclosure end card. |

---

## 5. Why Every Shot Exists (Shot-by-Shot Justification Table)

Every shot in `storyboard.json` carries an explicit `reason` field validated by our JSON Schema:

| Shot ID | Title / Beat | Duration | Stated Narrative & Cinematic Reason |
| :---: | :--- | :---: | :--- |
| `shot_01` | **The Humble Village Dawn** | `7.0s` | Establish humble origins in a rural Ethiopian highland village at dawn, creating visual contrast between poverty of circumstance and richness of spirit. |
| `shot_02` | **The Top Student by Candlelight** | `7.5s` | Show the father's brilliance and dedication as a top student reading by oil lamp, making his later near-loss of life emotionally devastating. |
| `shot_03` | **The Blind Pull of Friends** | `7.5s` | Illustrate how innocent peer camaraderie drew him into an underground student political group without understanding its true danger or ideology. |
| `shot_04` | **The Arrest & The Underground Cell** | `7.5s` | Transition sharply into low-key chiaroscuro lighting (iron bars, stone corridor) to convey the sudden terror of capture by regime soldiers. |
| `shot_05` | **The Exhausted Guards & The Miracle of Survival** | `8.5s` | The emotional core of the film: symbolically depict the tragic fate of the prisoner before him and how the guards' exhausted strength spared my father's life. |
| `shot_06` | **Stepping Back into the Sun (The Second Birth)** | `7.5s` | Visual turning point from dark subterranean stone to blinding golden morning light—marking the moment he felt born again. |
| `shot_07` | **Lesson 1: Discernment & Awareness** | `7.5s` | Deliver the first life lesson with a Symbolic forks-in-the-road / open book motif: examine and understand anything before you join it. |
| `shot_08` | **Lesson 2: Eyes of Compassion** | `7.5s` | Deliver the second life lesson through a warm close-up of empathetic human connection: suffering transformed into deep compassion for others. |
| `shot_09` | **Lesson 3: Gratitude for Freedom** | `7.5s` | Deliver the third life lesson over a sweeping wide shot of modern young Ethiopians walking freely in golden sunlight: cherish today's freedom and opportunity. |
| `shot_10` | **A Father's Legacy** | `7.0s` | Bring the story home to the present day—a warm portrait of the elder father and child looking toward the horizon, sealing the intergenerational bond before the AI end card. |
