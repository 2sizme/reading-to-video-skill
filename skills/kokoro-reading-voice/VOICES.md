# English Voice Catalog (Kokoro v1.0)

`scripts/speak.py` automatically selects `en-us` for `af_*`/`am_*` voices and `en-gb` for `bf_*`/`bm_*` voices.

## American English — Female (`af_*`)

| Voice ID | Tone / Best Fit |
|---|---|
| `af_heart` | Warm, expressive, clear — top default narrator / teacher |
| `af_bella` | Lively, engaging — great for storytelling & younger students |
| `af_sarah` | Calm, steady — ideal for informative/science reading |
| `af_nova` | Bright, modern — upbeat host or student character |
| `af_sky` | Soft, gentle — bedtime/calm stories |
| `af_nicole` | Smooth, intimate — quiet narration |
| `af_alloy` | Neutral, crisp — clear comprehension drills |
| `af_aoede` | Melodic, expressive — literary passages |
| `af_jessica` | Conversational — dialogue partner |
| `af_kore` | Clear, articulate — structured lessons |
| `af_river` | Relaxed, natural — casual dialogue |

## American English — Male (`am_*`)

| Voice ID | Tone / Best Fit |
|---|---|
| `am_michael` | Warm, clear male teacher — top default male narrator |
| `am_fenrir` | Deep, dramatic — adventure/history storytelling |
| `am_puck` | Energetic, playful — boy/young character or fun facts |
| `am_adam` | Classic, clear — documentary/explainer reading |
| `am_liam` | Friendly, approachable — student or peer character |
| `am_eric` | Crisp, measured — news/report style reading |
| `am_echo` | Calm, steady — secondary narrator |
| `am_onyx` | Deep, authoritative — formal quotes or announcements |
| `am_santa` | Jolly, theatrical — festive stories / character roles |

## British English — Female (`bf_*`)

| Voice ID | Tone / Best Fit |
|---|---|
| `bf_emma` | Crisp, warm British teacher — top UK female narrator |
| `bf_isabella` | Gentle, refined — literature & fairy tales |
| `bf_alice` | Clear, classic — IELTS / Cambridge-style listening |
| `bf_lily` | Bright, youthful — UK student character |

## British English — Male (`bm_*`)

| Voice ID | Tone / Best Fit |
|---|---|
| `bm_george` | Classic British storyteller — top UK male narrator |
| `bm_fable` | Expressive, lively — animated characters & fables |
| `bm_daniel` | Clear, neutral — academic / IELTS-style reading |
| `bm_lewis` | Warm, steady — friendly British host |

## Multi-Voice Casting Tips

- **Narrator + 2 characters (US):** `af_heart` (narrator) + `am_puck` (boy) + `af_nova` (girl)
- **Narrator + 2 characters (UK):** `bm_george` (narrator) + `bf_lily` (student A) + `bm_daniel` (student B)
- **Long non-fiction reading (avoid monotony):** Alternate section intros (`am_michael`) with main facts (`af_sarah`) and fun-fact callouts (`am_puck` or `bf_emma`).
- **Voice blending:** `kokoro-onnx` also accepts blended styles if needed, or keep discrete IDs for consistent character recognition.
