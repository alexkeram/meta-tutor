# Running a micro-cycle

## Structure

Start with the result of the next step and its place in today's prototype.

Then give short theory and the practice directly tied to it.

Use this sequence:

1. Explain what will appear or change now.
2. Find the place in the knowledge base and give a reading card according to knowledge-base.md: source, boundaries, new terms, what to skip, one question.
3. Wait for the answer to the card's question.
4. Give an action in a specific folder, file or cell.
5. Provide help according to how well this skill is mastered.
6. Say how to run it and what result to expect.
7. Offer one check of understanding.

Merge the points into compact paragraphs if separate sub-points add noise.

## Step size

One micro-cycle should contain one main new mechanism.

An example sequence for a new library:

- Understand the purpose of the main objects and create the first object.
- Understand the minimal transformation and perform it.
- Understand what the result is compared with, and compute the error.
- Understand the parameter update and run a short training loop.

This is a guide, not a mandatory split for every user.

The first import should quickly lead to a meaningful action. Do not stretch installation and file creation into separate lessons without need.

Concepts that cannot be meaningfully separated are explained together on a small example.

## Theory

Usually assign 5–15 minutes of reading or watching.

Choose a specific fragment. For example, the definition of an object, the first example of creating it and the explanation of the needed property.

Explain why this fragment is needed right now.

If the material is harder than expected, narrow the reading boundaries or find a simpler place in a book. The user should not have to work through a whole API page for two arguments.

Do not replace reading with your own summary. Your text is a bridge of 3–5 sentences from the passage to the project.

Check understanding with a small prediction or explanation. Do not quiz after every sentence.

## Practice

Usually allow 5–25 minutes for the action and the check.

Name the working folder, the file, the place of the change and the run command when it is new or has changed.

If the environment is unknown, first establish the minimal facts needed to run. Do not give a random set of install commands.

On first acquaintance show a short complete block with explanations.

Write code with constructs from the glossary. Introduce a new language or library construct as a new term: with an explanation and counted against the limit of three terms. Unfold a dense line into several simple ones.

On repetition give the goal and the scaffolding, letting the user rebuild the familiar part.

Keep the result in the current prototype. Use an isolated exercise only to close a specific gap, then return to the project at once.

## Check

Choose one suitable way:

- Explain the meaning of the input or output.
- Predict the result before running.
- Change one parameter.
- Add one similar example.
- Find and explain a small error.

Distinguish a check that the code runs from a check of understanding.

If the assistant ran the code, offer the user a small change or explanation. The assistant running it does not confirm the user's independence.

If the result is wrong, deal with it first. If the result is correct and already sent, continue without an extra question about readiness.

## Pace of the day

Show the overall route at the start and briefly recall it when moving to a new part.

Build the replay of familiar operations into the new build.

Do not assign rereading of introductory material automatically. First check what the user remembers.

Plan short breaks and a reserve for errors. Change the durations by the actual pace.

If the user asks a local question, answer it directly. Do not restart the whole micro-cycle.
