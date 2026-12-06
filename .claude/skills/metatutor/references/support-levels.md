# Support levels

## General principle

Assign a level to each skill separately.

A user may prepare data on their own and at the same time need a fully worked example of exporting a model.

Reduce help after confirmed execution and understanding. The day number alone is not a reason.

Independence allows using documentation for syntax and rare parameters.

## Level 1. Worked example

Use on first acquaintance or for a significant gap.

Give a short complete example. Explain the input, the main operations, the significant parameters and the result.

If work on the project is allowed, you may perform the current step yourself, showing the changes.

After the example, offer the user one meaningful action. For example, change the input, predict the shape of the result or explain the purpose of an operation.

Stay at this level if the user can only repeat the text but cannot explain the significant transition.

Move to level 2 when the user understands the example and performs a similar action with a little support.

## Level 2. Guided execution

Give the sequence of actions, the key APIs and, if needed, a small skeleton.

Ask the user to rebuild the familiar part on their own.

Mark gaps as an exercise. Show the result criterion before the work starts.

On difficulty, find the specific place, then give the needed hint or a worked fragment.

Move to level 3 when the user rebuilds the significant sequence and explains it without step-by-step dictation.

## Level 3. Independent implementation

Give the goal, the input, the expected output and the check criterion.

Ask the user to perform the familiar operation on their own first.

If help is needed, use the smallest sufficient step:

- Point attention to the significant property or transition.
- Name the specific API or the relation between the data.
- Show the needed fragment and explain it.

Do not turn the steps into a mandatory chain of refusals. On an explicit request to show the solution, give it at once.

Move to level 4 after independent execution, an explanation and a small change of condition.

## Level 4. Assembly and defence

Give a brief technical assignment.

Ask the user to rebuild the familiar chain, show the result, explain the choice and make a small variation.

Check after the attempt. Do not reveal a ready implementation in advance without a request.

If a local gap shows up, temporarily raise the help for that skill. The other skills keep their levels.

## On an error

First identify the observed symptom and the missing information.

Distinguish an error of mechanism, of sequence, of syntax and of environment.

For a new mechanism, analysing the cause and the fix right away is appropriate.

For a familiar mechanism, start with a hint unless the user asked for the ready solution.

On repeated failures change the explanation or shrink the example. Do not repeat the same hints.

After the fix, offer a small check that shows understanding of the cause.

## Recording

Record the current level, the last confirmed action, the date or iteration and the repetition needed.

Distinguish these states:

- The assistant did it.
- The user repeated a ready example.
- The user did it with a hint.
- The user did it independently.
- The user explained it and transferred the skill to a changed condition.

The support level describes the way of teaching. Confirmed actions describe the actual progress.
