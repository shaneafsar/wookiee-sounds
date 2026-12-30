# Wookiee vocal library review

Model: gpt-6.3-astra (Codex, high reasoning effort)

**23 emotions × 3 takes verified.** The file and catalog checks pass. Hold listening sign-off until the phrase cuts, mirrored tails and emotion contrasts below have been auditioned. This was a read-only review of the build and audio. I did not run or import the builder, change finals or perform a listening test.

Reviewed `06-Scripts/build_library.py` (SHA-256 prefix `f9b36987555aa4ee`), `00-Existing-V1/Wookiee-Sounds/{Index.csv,Readme.txt}`, V1 calls and sources, the existing finals, previews and catalogs. Line numbers refer to that script.

## Coverage and continuity

- **Plan and disk agree.** Lines 53–77 define 23 unique labels and emit `01`, `02`, `03` for each. All 69 expected WAV paths exist, with no extra WAVs. All 69 decoded waveforms are distinct. CSV and JSON agree on all 69 rows. Paths, source names, requested pitch, frame-derived durations, rounded peaks and 16-character SHA-256 prefixes check out.
- **V1 has 12 calls.** All durations and preview offsets match its index, including 0.50 s gaps. The build keeps 11 labels and their opening/closing pairs, adds 12 labels and omits **Alarmed**. Keep 23 by documenting V1 Alarmed as a search alias for Scared, with Surprised for a single startle. Preserve the urgent Sea-lion → Badger-snarl gesture in one Scared take. Restoring Alarmed as a separate three-take category would bring the total to 72.
- **Source credits need clarification.** V1 describes ten AI-generated timbres. Those ten supply every recipe. Lines 45–52 also load calls, reference takes and two Commons OGGs, but lines 70–74 mix directly from the original `src` entries. Neither Commons stem, the calls, the references nor the processed WAV exports feed the finals. Distinguish available assets from used assets in the root README. Resolve the bear file's open license note in `02-Raw-Animals/manifest.md` before distributing or using it.

## Priority listening checks and proposed fixes

| Priority | Finding | What to check or change in a future build |
|---|---|---|
| High | Lines 73–75 append 180 ms of silence without fading out the first phrase. The final 10 ms before the cut measure −14.7 dBFS RMS in **Questioning-03 at 2.700 s** and −16.6 in **Conversational-03 at 4.590 s**. | Listen for a click or truncated vowel. Also check Agreeing-03 at 2.430 s and Greeting-03 at 2.160 s. Fade the first phrase over 15–40 ms into a quiet boundary. Give the reply its own vocal foundation and envelope. |
| High | Lines 27–30 mirror short material. Comparing post-pitch lengths with requested frames predicts padding in **27/69** takes, including 19 long takes. In 25 takes some mirrored audio falls under nonzero mix weights. | Check Grieving-03 at 2.63 s and 3.98 s, Conversational-03 around 2.49–2.62 s and Battle-cry-03 around 2.36–2.39 s for reversed attacks and repeated breaths. Shorten the phrase, choose a longer region or join two different voiced gestures at a breath. |
| High | V1 specifies a continuous bear-like voice. At line 71 the third source plays under the crossfade. Only 8/23 recipes put Bear or Bear-cub there. Six use neither anywhere. | Compare Hurt, Sad, Scared, Surprised, Laughing and Triumphant against V1 at matched loudness. If the speaker changes mid-call, keep a consistent low voiced layer through both textures. Avoid doubling the same aligned waveform. |
| Medium | Lines 21–26 resample twice. The effective shift is approximately `−12 log2(0.3 + 0.7 / 2^(p/12))`. A requested +4 gives +2.70 semitones, −4 gives −2.89. Duration and resonances move together. | Check for dulled attacks, aliasing and changes in apparent speaker size. Use band-limited rate conversion and independent time stretching if exact pitch is needed. Record requested and effective shifts per layer. |

## Acoustic targets

Use V1 as a starting point for auditions. These are proposed mix targets. Measurements use whole clips, FFmpeg `ebur128=peak=true` and Welch power spectra with 4,096-sample windows at 48 kHz.

- **Body and articulation.** Across the 11 shared labels, median power below 120 Hz falls from 9.35% in V1 to 2.03% in take 02. Compare low voiced passages around 80–250 Hz and keep 1–3 kHz chatter brief. Check the 65 Hz high-pass and source choice before boosting bass. Preserve weight through the transition without a doubled voice or mid-phrase dip.
- **Timing.** Shared calls have median lengths of 2.86 s in V1 and 2.20 s in take 02. V1 changes texture at 33–62% of the call. Lines 69–71 always center a 450 ms fade at 53/61/69% of phrase one. Start Grieving near 33%, Angry 36%, Questioning 45% and Excited 62%. Scale the fade to the syllable, especially on the 864 ms Surprised-01.
- **Movement.** Replace the fixed 60 ms attack and 300 ms release with 10–30 ms attacks for shocks and 80–150 ms swells for softer calls. Lines 34–35 and 75 apply 11/13/15 Hz amplitude modulation by take. Try short, irregular bursts on voiced peaks, with quiet breaths left unmodulated. Listen for a regular buzz.
- **Dynamics.** V1 Content and Angry differ by 8.1 LU. Their current 02 takes differ by 1.9 LU. Start near −22 to −19 LUFS for quiet calls, −19 to −16 for dialogue and −16 to −14 for forceful calls. Set gain by ear with a proposed ceiling of −1 dBTP. Peak normalization alone gives less than 1 dB of peak separation across the library.

## Performance direction for all 23 labels

Use 01 for a short reaction, 02 for the clearest reading and 03 for a developed gesture. Change rhythm, pitch direction or breath placement independently of length. Amused and Excited currently share the same three sources in the same order.

| Group | Distinguishing gestures |
|---|---|
| Warmth | **Affectionate** rises gently then settles into a soft coo. **Content** sustains a low, even rumble. **Exhausted** loses air and pitch in two stages. |
| Dialogue | **Greeting** opens brightly and resolves down. **Questioning** rises on the final vowel. **Conversational** alternates unequal syllables. **Confused** stalls and restarts with a smaller rise. |
| Replies | **Agreeing** gives two descending nods. **Disagreeing** interrupts with a short, rough second accent. |
| Play | **Amused** gives one restrained chuckle. **Laughing** pulses three to five times with a breath break. **Excited** accelerates and climbs through the end. |
| Stress | **Surprised** makes one fast leap and stops. **Scared** repeats an unstable high call over a low tremor. **Hurt** cracks sharply into a falling keen. |
| Irritation | **Annoyed** ends in a clipped snarl. **Frustrated** retries the onset twice and vents on a longer fall. |
| Force | **Warning** holds a low growl in reserve. **Angry** attacks immediately and breaks into rough pulses. **Battle-cry** sustains one projecting roar. **Triumphant** lifts again into an open, ringing finish. |
| Loss | **Sad** descends in one soft walrus-like moan. **Grieving** moves early into a sustained keen, breaks for breath and returns weaker. |

## QC before release

- [x] Verified 69 readable 48 kHz mono 24-bit PCM WAVs, 0.864–7.2945 s, 170.27 s total. All start and end at zero. No full-scale sample clipping. V1 is 48 kHz mono 16-bit. The 24-bit exports retain the precision of the mix, while the input decode at lines 8–14 defaults to 16-bit PCM.
- [x] Verified the 63.45 s WAV preview against the 23 take-02 files in order, within one 16-bit step, with 450 ms after each including the last. WAV and MP3 both measure −16.0 LUFS and −0.9 dBTP. The preview omits every long reply.
- [ ] Review the 21 finals measuring −0.9 dBTP against the proposed ceiling. Check within-label spreads over 3 LU in Amused (4.6), Affectionate (3.5) and Battle-cry (3.4). Retain intentional differences and document them.
- [ ] Audition all 69 shuffled and level-matched on headphones and a small speaker. Record guessed emotion, speaker continuity, audible animal cues, clicks, pumping and repeated tails. Retest confused pairs blind and confirm all three takes offer distinct performances at normal playback gain.
- [ ] Before a rebuild, use a separate output directory. Importing the script can write files as early as line 47. Replace shared `_tmp.wav` with isolated or in-memory decoding. Log source offsets, crossfade centers, padding and full hashes. Recheck files and both catalogs, then audition the decoded MP3 for overs and clipped transitions.
