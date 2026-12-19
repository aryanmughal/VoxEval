# Learn VoxEval Drive Lab from one conversation

A hands-on introduction to the backend, speech pipeline and experimental method. Work in the research copy. The first five minutes require no model downloads if the app is already open.

## 1. Make a prediction before you click

Open [Drive Lab](http://127.0.0.1:3157/drive). Choose Navigation 1, English, Rules and Edit text.

The first instruction is “Navigate to Pune station and avoid tolls.” The speaker then says “Actually, Shivajinagar. Keep the rest the same.”

Write down the two things the assistant should remember. One changes. The other survives. The computer represents that as two dictionaries.

```python
before = {"destination": "Pune station", "tolls": "avoid"}
expected = {"destination": "Shivajinagar", "tolls": "avoid"}
```

A dictionary maps keys to values. The keys are the fields that matter for a task. A state is a snapshot of those values. You can inspect a value with `before["tolls"]`. A field is sometimes called a slot in dialogue research.

Press **Copy original** and **Run comparison**. Both rows should pass. Return to the editor. Press **Insert an error** and run again. The edited text now asks for Mumbai airport. The destination should fail. Avoiding tolls should still pass. You changed an input deliberately, so this demonstrates the scoring logic. It does not measure Whisper's accuracy.

Now type “Actually, Shivajinagar. Allow tolls.” Predict the result. The destination should pass while tolls fail. If you can explain why these failures differ, you understand the main idea.

## 2. Read your first function

Open [drive_service.py](../backend/app/services/drive_service.py) and find `score`. Start by writing this simpler version yourself.

```python
def mistakes(expected, actual):
    errors = []
    for field in expected:
        if actual.get(field) != expected[field]:
            errors.append(field)
    return errors

actual = {"destination": "Shivajinagar", "tolls": "allow"}
errors = mistakes(expected, actual)
print(errors)       # ['tolls']
print(not errors)   # False
```

- `def` names a repeatable operation. The arguments supply its input.
- Iterating over a dictionary gives its keys. `actual.get(field)` yields None if a field is missing. An unknown value cannot earn credit here.
- `append` adds an item to a list. An empty list is false in a Python condition, so `not errors` means all fields match.
- The project writes this loop as a list comprehension. Read it from the `for` part first.

The grader knows the expected values. The assistant only sees the instructions, prior output and the possible values for the domain. Passing expected values into the model would leak the answer.

## 3. Follow the data through your own API

Open [page.tsx](../frontend/src/app/drive/page.tsx) and search for `submit`. React keeps the current dropdown values and text in state. Clicking Run comparison sends an HTTP POST. Next.js forwards the browser's same-origin /backend-api path to the local FastAPI process. The API turns input into a Python object, performs the experiment, saves JSON in the research SQLite database, and sends the results back.

You can bypass the interface and send the same experiment from a Python terminal.

```python
import httpx

case = {
    "case_id": "navigation-1-english",
    "engine": "rules",
    "transcript": "Actually, Mumbai airport. Keep the rest the same."
}
response = httpx.post("http://127.0.0.1:8157/api/v1/drive/compare", json=case)
response.raise_for_status()
run = response.json()
for result in run["results"]:
    print(result["condition"], result["state"], result["errors"])
```

The backend needs to be running. Try [the interactive API](http://127.0.0.1:8157/docs) if you want to change the request without writing any frontend code.

In [drive_routes.py](../backend/app/api/drive_routes.py), find `Pair`, `compare` and `execute`. Pydantic checks the field types, allowed engines and length limits before your function runs. Sending an extra field gets an HTTP 422 response. A missing scenario gets a 404. An unavailable model is a service error, not a wrong answer. Bad infrastructure should not get counted as language-model failure.

The browser uses JSON for text and multipart form data for files. The `async` functions can pause at `await` while another local process responds. The expensive synchronous audio operations run in worker threads so they do not hold up the API's event loop.

## 4. Build the experiment in your head

Open [drive_cases.py](../backend/app/services/drive_cases.py). `DOMAINS` defines navigation, climate, music, weather and calls. Every domain has two fields. `PAIRS` gives four transitions. `generate_cases` loops over domain, transition and language variant.

5 domains × 4 transitions = 20 underlying scripts. English, Hindi and Romanized Hinglish versions bring the catalog to 60 entries. Rewording the same script does not create an independent new driving situation. These scripts come from templates. They are not recordings or an official dataset.

In [drive_service.py](../backend/app/services/drive_service.py), read `run_pair` slowly.

```text
Driver's first message as text
          |
          v
Actual assistant output on turn 1
          |
          +-- same history + intended correction ------> state A
          +-- same history + clean transcript ---------> state B
          +-- same history + noisy transcript ---------> state C
          |
          v
Compare each final state independently with the expected dictionary
```

Each branch receives the same first assistant output. Giving branch B the result of A would contaminate it with the correct answer. The program reuses the answer for identical strings within one run. It treats silence as no update. A second-turn success can still follow a first-turn mistake. Check `initial_ok` separately.

The earlier single-question benchmark sends the written question to the assistant and computes speech errors separately. Drive Lab gives the candidate assistant the actual recognized words. That is what lets us study downstream consequences. Only the second turn varies. The historical benchmark is preserved for comparison.

## 5. Understand both assistants

**Rules.** `match_slots` normalizes text and looks for known phrases. When a single value matches, it updates that field. With no match it keeps the old value. Conflicting clues produce an unknown. The vocabulary comes from the templates. That makes this a useful check on implementation and a favorable setting for the rules. It cannot reliably handle arbitrary paraphrases or negation.

**Qwen.** Choose the local Qwen model under Assistant. The code sends a system instruction, user messages and prior assistant output to Ollama. The model processes tokens, pieces of text represented by integer IDs. Its pretrained transformer uses attention to combine signals from earlier tokens. At generation time it produces scores called logits over possible next tokens. Softmax converts logits into probabilities.

```text
P(token i) = exp(logit i) / sum over j of exp(logit j)
```

Near-greedy decoding favors a high-scoring token. We set temperature to zero and request a fixed seed. A JSON schema constrains the available fields and values, with null allowed. The schema can enforce valid structure, but the model can still choose the wrong destination. A restricted vocabulary also makes the task easier than open-ended navigation. Backend versions and hardware can still affect outputs.

This is inference. No neural network weights were updated. Our simulator evaluates predicted structured requests. It cannot verify a physical car, real navigation service, or spoken reply. A useful later experiment would compare the words of a verbal confirmation with a separate tool execution log.

## 6. Go from sound to text

Choose **Piper voice** with English and run. Piper synthesizes the second instruction. You can also choose **My audio** and read just the correction into the microphone. Use your own speech or obtain permission. The recognizer works best when you read the script exactly. If you improvise, the word-error measure also counts your wording changes.

[drive_audio.py](../backend/app/services/drive_audio.py) decodes a limited WAV, averages stereo channels and resamples to 16,000 measurements per second. PCM stores sound amplitudes as numbers. The server takes one source clip and makes two variants. By default it adds Gaussian noise to one. A supplied background WAV is cropped or repeated to the required length.

For signal samples x and noise samples z, power is the average squared amplitude.

```text
P(x) = sum(x[i]^2) / N
SNR in decibels = 10 log10(P(x) / P(noise))
a = sqrt(P(x) / (P(z) × 10^(SNR / 10)))
mixed = x + a × z
```

Why the square root? Multiplying every sample by a multiplies power by a squared. At 10 dB the signal has ten times the added noise power. At 0 dB the powers are equal. Both copies receive a common gain to avoid clipping, which would otherwise introduce distortion. The SNR is relative to added noise. A microphone can already contain background sound.

Whisper maps audio features into text. A simplified description is audio waveform → time-frequency representation → encoder features → decoder tokens → transcript. The existing [Whisper service](../backend/app/services/whisper_service.py) runs locally with voice activity detection, which can produce an empty transcript. English and Hindi get language hints. Hinglish uses automatic language detection and may come back in another script. Raw WER across different scripts cannot support a fair language ranking.

The server discards the working WAVs. The browser can retain a selected file while the page is open. Saved runs include text, recognition settings and audio hashes. The checksums identify inputs but cannot reconstruct them. For repeatable human experiments keep consented input files in separate private storage. Avoid including real phone numbers or addresses.

## 7. Calculate the metrics yourself

Word error rate uses edit distance. Replace a word, delete a word or insert a word. Count the smallest possible total number of edits.

```text
WER = (substitutions + deletions + insertions) / number of reference words
```

The dynamic program in [evaluation_service.py](../backend/app/services/evaluation_service.py) builds distances for successively longer prefixes. In a cell, consider deleting a word from the first prefix, inserting one from the second, or matching the two final words. A match costs zero, a mismatch costs one. Only the previous and current rows are needed. Time grows with the product of the two lengths.

VoxEval preserves punctuation, folds case and normalizes whitespace. “Actually, low volume.” versus “Actually, no volume.” is one substitution in three words, or 33.3%. In the complete sentence that denominator is larger. Insertions can push WER over 100%. The pilot pools edits across cases before dividing, so longer prompts have more weight.

**Exact task success** is the fraction of final states matching every target field. **Conditional loss** asks how often a task that worked with text stopped working when given the transcript. **Recovery** counts the opposite transition.

| Result from the saved English pilot | Text | Clean | Noisy |
|---|---:|---:|---:|
| Correct final states | 19/20 | 17/20 | 14/20 |
| Success | 95% | 85% | 70% |
| Pooled word edits | — | 23/155 | 29/155 |
| Lost among 19 text successes | — | 2/19 | 5/19 |
| Recoveries from text failures | — | 0 | 0 |

The difference between 95% and 70% is 25 percentage points. The noisy conditional loss is 5/19, about 26.3%. Those questions have different denominators. The extra losses from *adding noise to clean speech* are three cases in this run. All five losses relative to text cannot be attributed solely to added noise.

[drive_batch.py](../scripts/drive_batch.py) also computes a descriptive paired bootstrap interval. A paired difference per case is speech success minus text success, giving −1, 0 or +1. Draw whole case differences with replacement, average them and repeat 2,000 times. Inspect the middle 95% of those averages. The scripts share templates and come from one voice, so these are exploratory intervals. They cannot establish a population-level effect for drivers.

## 8. Diagnose three actual cases

Open [the pilot](../frontend/public/drive-pilot.html) in a browser. Each row expands.

1. **Climate 3.** The reference asked for the passenger side. The model kept the driver side despite receiving exactly the intended words. That failure occurs without any recognition errors.
2. **Calls 1.** Text changed Asha to Ravi. The clean transcript contained “Revy” and the noisy transcript contained “ready.” In both speech branches the assistant kept Asha. This is a downstream task loss. To distinguish voice pronunciation from recognition quality we would need a verified recording and a listener's transcript.
3. **Climate 1.** A number was rendered as digits in noisy speech and the correct temperature was still selected. Large string differences need not change the task.

The first state was wrong on Calls 4, but the final state recovered. No final retained-field errors were observed in this small batch. That is a reason to design tougher follow-ups, not evidence of perfect memory.

## 9. Run your own small study

Use the commands in [README](../README.md). First compare the provided reports with `docs/pilot-english/summary.json`. Try a fresh two-case batch and inspect the raw JSON. Do not expect identical newly synthesized audio on every run.

Then try these exercises in order.

1. Rewrite the grader without looking at the function. Test a wrong destination, missing value and forgotten toll preference.
2. Switch to Hindi or Hinglish. Compare the literal baseline with Qwen on the same pasted transcript. Predict a failure caused only by different spelling.
3. In the test suite, find the spy that captures the exact messages sent to the solver. Explain why the reference correction never appears in a separate noisy history unless the texts are identical.
4. Add a fifth transition to one domain. Check that every generated script changes exactly one field. Keep the saved pilot version fixed and give any changed experimental protocol a new identifier.
5. Record the same correction with consent from different speakers. Separate speakers and scenario families across development and final evaluation. Decide your main comparison before looking at outcomes.

## 10. Explain the contribution in an interview

Start with a concrete failure. Explain why the written prompt must be held fixed, what ASR changes, how the assistant is scored and where the inference stops. Show the actual Calls 1 row, then Climate 3 as a counterexample. Explain why a small synthetic pilot cannot tell you how well this works in real cars.

For the broader context, read [the IIT Bombay and Hyundai paper](https://aclanthology.org/2025.acl-industry.93/). Compare its follow-up evaluation design with this experiment. Describe this project as an independent implementation. No partner data or official benchmark was used.

**Next research milestone.** Collect human transcripts, independent ratings and realistic background recordings. Design held-out splits before training a neural scorer. Compare any learned method against the literal and structured-state baselines. Only consider reinforcement learning for choosing the next test once a trustworthy reward and an independent test set exist. Otherwise a generator can earn rewards by exploiting the grader.
