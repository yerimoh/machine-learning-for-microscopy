# SEM images → knowledge graph: next steps

- Written: 2026-12-15
- Based on the Slack discussion with Zaki (2026-12-15). Zaki agreed with this plan.
- Next: the hackathon starts tomorrow morning (New York time), with a materials domain expert joining.

## Terms

| Term | Meaning |
|---|---|
| Knowledge graph | Pieces of information (materials, conditions, images, ...) as points, with the relations between them as lines |
| SAM | An AI model that finds particles or pores in an image and draws their outlines. We used the outlines to measure size |
| Caption | The text under a figure in a paper |

## Where we are (done in the pilot)

- Built a knowledge graph from 10 papers. Full record: [`pilot/PILOT_LOG.md`](pilot/PILOT_LOG.md).
- Each paper's graph is separate. Even when the same material or condition appears in two papers, they are not connected.
- Different names for the same thing are not grouped. As a result, only 381 of the 712 author statements that name a sample (54%) are linked to that sample.
- The graph contains 155 values measured from images, and 118 of them were measured with SAM.

## Next steps (in order)

### 0. Remove SAM results

Take the SAM measurements out of the graph. SAM can't yet separate objects accurately across different kinds of images (Zaki's point). We won't use it for new papers either.

### 1. Make questions

Decide which questions to ask, based on an image, its caption, and the paper text. Zaki's standard questions and where to look for answers:

| Question | Where to find the answer |
|---|---|
| What is the research objective of this paper? | Title, abstract |
| What is the material studied in this image? | Image, caption, paper text or table that refers to the image |
| What is the imaging protocol followed to make this image? | Image, caption, paper text or table that refers to the image |
| What properties are measured for this material? | TBD |
| What information is available about the material's microstructure? | TBD |
| What phenomenon is shown in the image? | TBD |
| What is the reason behind the phenomenon observed in the image? | TBD |

Extra question: "What would happen if the SEM parameters (voltage, working distance, magnification) were changed?" We'll use this only for papers where the same specimen is imaged under several conditions.

An AI model generates the questions from the image, caption and paper text.

### 2. Extract information

From each paper, extract:

- the material
- processing conditions
- testing conditions
- what the image shows
- how that affects the material's behavior

To decide with the expert: what to extract and how. For example, whether to organize it as "processing → structure → properties → performance."

### 3. Match names

Group different names for the same sample or material into one, e.g. "S-1" and "S1". Different crystal phases are different materials and stay separate, e.g. α-Si3N4 and Si3N4.

To decide with the expert: how far to use public material databases (Materials Project, PubChem).

### 4. Connect information

Link the extracted information together. If two papers share a material, connect them too.

To decide with the expert: what to connect to what, and with which relations.

### 5. Find answers

When a question comes in, don't search the whole graph. First pick the parts that look relevant, then find the answer there.

To decide with the expert: how to pick the relevant parts: by word overlap (BM25), by similar meaning (embeddings), or by relations extracted automatically from sentences (OpenIE).

### 6. Evaluate

- Set aside a few papers from each domain and ask questions picked from step 1.
- Another AI model and a human both check whether the answers are correct.

## To prepare before the hackathon

- Draft the TBD cells in the step 1 table.
- Find how many of the 61 papers image the same specimen under several SEM conditions.
- An example for the expert: the information extracted from one figure, and the questions made from it.

## Not decided yet

- Which AI model we will train and evaluate during the hackathon. So far the discussion only says we need time to train and evaluate a model.
