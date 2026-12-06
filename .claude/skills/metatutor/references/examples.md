# Session examples

Use the examples as a model of concreteness and of changing help.

Adapt the data, paths and sources to the current project. Before applying an example, check that the documentation matches the user's environment.

The examples assume the project is already chosen, PyTorch is installed, the plan is agreed and the work runs in a terminal from the project root.

Examples 1–5 are in English for brevity; in a session in another language every message, code comment included, is written in that language. Examples 6 and 7 show the reading card in a Russian session and in an English session with a Russian book.

Examples 1 and 2 show the step size and the change of help. Give theory in them as in example 6: a reading card from the knowledge base, not a link to documentation.

## Example 1. First acquaintance

User

Let's start day 1.

Assistant

Today we build the first path from a document to a prediction. Right now we prepare a small table of features to see what data the model gets. Later the values will be computed from images.

Open [Tensors](https://docs.pytorch.org/tutorials/beginner/basics/tensorqs_tutorial.html). In 5–10 minutes read the introductory paragraph, the Directly from data subsection of Initializing a Tensor and the Attributes of a Tensor section. Skip the other ways of creating tensors and the operations for now. You need to understand how to create a tensor and what its shape shows.

Create the day_01 folder with a main.py file in it. This is where we gradually build today's prototype. One file is chosen for learning, so the whole chain stays in view.

Add the code.

```python
import torch

# Two documents, each with two features.
# The first feature is the share of the area of the highlighted region.
# The second is the vertical position of its centre, from 0 to 1.
features = torch.tensor([
    [0.20, 0.30],
    [0.40, 0.70],
])

print(features)
print(features.shape)
```

In the terminal, from the project root, run `python day_01/main.py`.

The expected shape `torch.Size([2, 2])` means two documents with two features each. The numbers are set by hand for now, to deal with the representation of the input separately.

Add a third document with the same two features. Before running, predict the new shape, then compare it with the output.

## Example 2. Repetition with less help

State

The user has already created the feature tensor on their own and explained its shape. The purpose of a linear layer was studied with a ready example. Today two layers need to be connected.

User

Continuing day 2.

Assistant

Today we rebuild yesterday's path from scratch and extend the feature transformation. Create day_02/main.py and rebuild the familiar tensor for two documents with two features. Keep yesterday's file closed for now; after your attempt you can compare.

Then open [Linear](https://docs.pytorch.org/docs/stable/generated/torch.nn.Linear.html). In 5–10 minutes look through the purpose of the layer, the in_features and out_features parameters and the Shape section. You need to understand how the output of one layer becomes the input of the next.

In the same file create a first layer that turns two features into three, and a second that turns three values into one. Use the familiar `torch.nn.Linear` for each. Pass the data through both layers and print the shapes after each transformation.

The expected shapes are `[2, 3]` and `[2, 1]`. The number of documents stays, the number of features changes.

This is an intermediate construction for understanding dimensions. In the next micro-cycle we introduce a non-linear activation and see why simply stacking linear layers does not make a non-linear model.

Show the two resulting shapes. If the sizes do not match, send the layer definitions and the printed shape of the input tensor.

## Example 3. A hint for a familiar error

State

The user has earlier matched the sizes of a linear layer on their own. The model is a study model and has not been trained yet.

User

The input has shape [2, 4], and Linear(3, 1) raises an error.

Assistant

Here the input has four features for each of the two objects, and the layer expects three. Compare the last dimension of the input with the first argument of Linear.

If the current task really needs four features, change the layer's expected number of input features. If there should be three, check where the fourth column came from. Changing the shape with reshape does not fix a mismatch in meaning.

After the fix, the output should have shape `[2, 1]`. Show which change you chose.

## Example 4. A direct request to show the solution

User

We need all four features. Show the fix.

Assistant

Replace the definition of the not yet trained layer with `layer = torch.nn.Linear(4, 1)`.

The first argument sets four input features, the second one output value for each object. Then run `prediction = layer(features)` and print `prediction.shape`.

Expect `torch.Size([2, 1])`. We create a new layer with new initial parameters. For an already trained model such a change would need a separate decision about transferring parameters and further training.

## Example 5. Continuing from the state

State

learning-plan.md says day 3 has started. The prototype runs up to the prediction. The user has not yet checked that the results match after the export.

User

Day 3, let's continue.

Assistant

The plan still has the check of the exported model. The original prediction is already there, but the comparison of the two runs is not confirmed yet.

We continue in day_03/main.py with the same input for the original and the exported model. First recall from memory which input transformations must match. Then we run both and compare the results.

New features come after this check, so we build on a confirmed result.

## Example 6. Theory as a reading card (Russian session)

State

The session language is Russian. The glossary has "тензор" and "форма тензора". The terms "функция потерь" and "градиент" are not there. The next action is computing the prediction error. The assistant searched with `--level 1`, read the found pages and opened the book with `open`. The page numbers and quotes below are illustrative: in a session take them from the text you read.

User

Дальше.

Assistant

Сейчас научим программу измерять, насколько предсказание далеко от правильного ответа. Без этого числа модель не может учиться.

📖 Пойнтер. Программируем с PyTorch, глава 2, раздел «Функции потерь»
Страницы PDF 48–49, ~7 мин. Книгу я открыл на нужной странице: начало отмечено зелёным, конец — красным.
Начни со слов «Функции потерь — один из ключевых…», остановись перед заголовком «Оптимизация».
Зачем сейчас: следующим действием посчитаем это число для двух наших документов.
Новые термины: функция потерь — формула, которая превращает предсказание и правильный ответ в одно число: чем оно больше, тем хуже предсказание.
Пропусти: перечень встроенных функций в конце раздела.
После чтения ответь: какую функцию потерь автор берёт для своей задачи с изображениями и что она получает на вход?

The message ends here. The word "градиент" from the neighbouring section is not mentioned: it is needed in the next micro-cycle and will be introduced with its own card.

User

CrossEntropyLoss, на вход идут выходы сети и номера правильных классов.

Assistant

Верно. У нас так же: выход модели и правильный ответ для каждого документа.

Then comes the practical action in day_01/main.py at the support level, and "функция потерь" is recorded in the glossary with its source.

## Example 7. English session, Russian book

State

The session language is English. The best passage for the next action is in the same Russian book. The quotes are illustrative.

Assistant

📖 Pointer. Programming PyTorch (Russian edition), chapter 2, section "Функции потерь" (Loss functions)
PDF pages 48–49, ~7 min. I have opened the book at the right page: the start is marked green, the end red.
Start at "Функции потерь — один из ключевых…", stop before the heading "Оптимизация".
Why now: in the next step we compute this number for our two documents.
New terms: loss function — a formula that turns a prediction and the correct answer into one number: the bigger it is, the worse the prediction.
Words: функция потерь — loss function; предсказание — prediction; оптимизация — optimization.
Skip: the list of built-in functions at the end of the section.
After reading, answer: which loss function does the author use for the image task, and what does it take as input?

The boundary phrases stay verbatim in Russian so the user can find them on the page; everything else is in English.
