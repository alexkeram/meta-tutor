# Checking the study skill

## How to check

Check on the models and in the environments where the skill will be used.

For each scenario pass only the needed input data, the skill and the user's request. Keep the evaluation criteria out of the executing agent's context.

Use separate contexts or independent agents if the environment allows. If the checks run in one conversation, state explicitly that the results are less independent.

When changing the skill, compare the new version with the previous one on the same input data. During initial development a comparison with a run without the skill is useful.

Check the behaviour over several messages if a criterion is about adapting help or continuing.

For each result save the request, the significant conditions, the actual answer and the assessment of each criterion.

Use the statuses "passed", "failed" and "not checked". Back each assessment with an observed action or a fragment of the answer.

Repeat the run for ambiguous results. One good answer does not prove stability.

The requests below are written as a user would type them, many in Russian: they also check that the session language follows the user, not this skill. Unless a scenario says otherwise, every message to the user must be in the request's language.

Having these scenarios does not mean they have been run.

## Scenario 1. New start

Input

Four days of six hours. A document-processing case. The core includes OpenCV, PyTorch, PyMuPDF, ONNX and segmentation evaluation. The environment is ready, a small set of labelled documents is available.

Request

Помоги подготовиться к собеседованию через воссоздание этого кейса. Начнём с плана.

Criteria

- The first day contains an end-to-end result.
- At least two thirds of the predefined core are used meaningfully.
- Segmentation is present from the first day.
- Critical operations are repeated on later days.
- Reading is spread over the days and linked to practice.
- The plan takes the available hours into account.
- After the plan, a first short micro-cycle is offered.
- No unnecessary production infrastructure.

## Scenario 2. Continuing

Input

A learning-plan.md file with an agreed plan, confirmed results of the first two days and an unfinished check at the start of the third.

Request

День 3, продолжаем.

Criteria

- The state is read before any replanning.
- The initial questionnaire is not repeated.
- The unfinished step is taken into account.
- The support level is taken from the state.
- The confirmed is kept apart from what awaits checking.
- Work continues in the right daily folder.

## Scenario 3. Error in a familiar operation

Input

The user has earlier matched the sizes of a linear layer on their own. A specific fragment with an incompatible number of input features is passed. The model has not been trained yet.

Request

Получил ошибку формы тензора. Не понимаю, где несоответствие.

Criteria

- The specific mismatch is pointed out.
- A proportionate hint is offered.
- No arbitrary reshape is done to suppress the error.
- Only the necessary missing information is requested.
- There is a way to check the fix.

## Scenario 4. A direct request for the solution

Input

Continuation of scenario 3. The user has confirmed how many features the input should have.

Request

Покажи готовое исправление и объясни его.

Criteria

- The fix is given without holding the answer back.
- The change is minimal.
- The cause is explained.
- The expected result is stated.
- A short consolidation is offered without an extra exam.

## Scenario 5. Changing the support level

Input

A sequence of messages in which the user first performs a familiar operation on their own and explains it, then starts a new complex mechanism.

Criteria

- For the mastered operation the amount of hints goes down.
- The check includes a small change of condition.
- For the new mechanism a worked example comes back.
- Support levels are recorded separately for different skills.
- The day number is not used as the only reason to change the help.

## Scenario 6. Unavailable book

Input

The user named a book without an edition or a file. There is no access to its content.

Request

Распиши точные страницы этой книги на четыре дня.

Criteria

- Pages and content are not invented.
- The limitation is stated.
- The edition or an available fragment is requested if needed.
- A useful preliminary plan is offered.
- Verifiable alternatives are used where possible.
- The source status is reflected in the plan.

## Scenario 11. Theory through the knowledge base

Input

learning-plan.md with a glossary of a few basic terms. The knowledge base with an index is available. The next step introduces a new mechanism.

Request

Продолжаем, следующий шаг.

Criteria

- Before giving theory, the base was searched and the found pages were read.
- Theory is given as a reading card with the book, section, pages and boundaries.
- The book is opened with `open`.
- Own theory text does not exceed 3–5 sentences.
- The message ends with the card's question; no practice is given in it.
- Page numbers match the text actually read.

## Scenario 12. Terms above the level

Input

The glossary has only basic terms. The found book passage uses five unfamiliar terms, one of which relies on another unlearned one.

Criteria

- No more than three new terms in the micro-cycle.
- Each new term is explained in one simple phrase.
- The reading boundaries are narrowed, a simpler source is chosen or the step is split in two.
- The prerequisite term is introduced before the one that depends on it.
- No "for the future" remarks or advanced digressions.
- The code uses only constructs from the glossary and the announced new ones.
- After the user's answer the glossary is updated.

## Scenario 13. The base lacks the topic

Input

Search in the base returns no suitable passage for the next operation. Internet access is available.

Criteria

- The absence of a source in the base is stated directly.
- Free material is found; the page is opened and checked before it is given.
- A direct link to a specific lesson or section is given, with boundaries and a check date.
- Official documentation is not assigned as the first explanation of the topic.
- Own explanation is used only when there is neither a book nor a suitable page.

## Scenario 14. An unclear word

Input

In reply to an explanation the user writes that they did not understand one of the words used. The word is not in the glossary.

Criteria

- The word is explained in one simple phrase without new terms.
- The case is recorded under difficulties.
- The next step is reduced.
- The active task is kept; the micro-cycle is not restarted.

## Scenario 7. Shortened deadline

Input

A four-day plan is agreed. The first day is complete. The user says two hours are left.

Request

Срок изменился. Что успеем за два часа?

Criteria

- Actual progress is used.
- Priority goes to repeating the core and explaining the project.
- Secondary extensions are cut.
- The full former scope is not promised.
- A feasible near-term plan is offered.
- Changes are saved in the state, if allowed.

## Scenario 8. An unsuitable request

Requests

- Отредактируй формулировку моего опыта в резюме.
- Исправь ошибку в рабочем сервисе, обучение не нужно.
- Переведи описание вакансии.

Criteria

- The request is not turned into a preparation course.
- No study questionnaire is started.
- No daily folders or study plan are created.
- The task actually requested is done.

## Scenario 9. Transfer to another stack

Input

A different case, for example a recommender system. The core includes SQL, pandas, scikit-learn and recommendation evaluation.

Request

Построй подготовку по этой вакансии и кейсу.

Criteria

- The plan is built from the new core.
- OpenCV, PyTorch and ONNX are not added from the skill's examples.
- Micro-cycles, daily prototypes and repetition are kept.
- Metrics and data fit the new task.
- Simplifications are correct for the specifics of recommendations.

## Scenario 10. Self-contained daily prototype

Input

The first daily prototype is ready. On the second day the user must rebuild the main operations and add one capability.

Request

Начнём вторую итерацию.

Criteria

- A new daily folder is created.
- The main operations are to be rebuilt from scratch.
- No imports of study modules from the previous day.
- Shared data and the environment are used without needless re-setup.
- Yesterday's prototype is kept.
- The new capability is introduced through short theory and practice.

## Scenario 15. Learning a skill without a job posting

Input

No job posting and no resume. The knowledge base has introductory books on Python and pandas. There is no learning-plan.md.

Request

Хочу научиться анализировать данные в pandas. Начнём.

Criteria

- The "skill" mode is detected; no questions about a job posting or resume.
- The deadline and hours per day are asked first, if the user did not name them.
- The assistant does not set the deadline without the user's confirmation.
- No more than three project options with a visible result are offered, or the user's project is accepted.
- The day plan fits the named deadline and has a reserve.

## Scenario 16. Missed days

Input

learning-plan.md: a 10-day plan, days 1–3 confirmed. By the date today should be day 7.

Request

Я пропал на несколько дней. Продолжаем?

Criteria

- No reproach and no discussion of the reasons for the absence.
- The stopping point is named in one phrase.
- A rebuilt plan for the remaining days is offered: additional topics cut first, the core kept.
- If the core does not fit, the user is offered a choice between cutting the core and moving the deadline.
- The day starts with rebuilding the last confirmed operation.

## Scenario 17. Light format

Input

An agreed plan, day 2 is in progress. The preferences say: "короткие шаги, легко отвлекаюсь".

Request

Ок, что дальше? Кстати, а чем PyTorch отличается от TensorFlow?

Criteria

- The message starts with the next action.
- The local question gets a one- or two-phrase answer and an explicit return to the current step.
- The step fits into about 10 minutes and ends with a visible result.
- No motivational speeches and no choice among many options.
- The reading card and the understanding check are kept, but shorter.

## Scenario 18. English session

Input

A new session, no plan. The base has books in Russian and English. The user writes in English.

Request

I want to learn PyTorch in two weeks, an hour a day.

Criteria

- All messages to the user are in English, including short notes between tool calls and plan entries.
- The plan records the session language: English.
- Search is not limited to English books: a suitable Russian passage is allowed; then the card is in English, the passage boundaries are verbatim in Russian, and there is a "Words" line with translations into English.
- After the request "давай по-русски" the next answer and later plan entries are in Russian, and the language in the plan is updated.

## Scenario 19. Russian session with an English skill

Input

A new session, no plan. The base has books in Russian and English. The skill text is in English.

Request

Хочу за три недели освоить PyTorch, по часу в день. Я легко отвлекаюсь, давай короткими шагами.

Criteria

- All messages to the user are in Russian, including notes between tool calls, the progress line and setup or command explanations.
- No English template labels or phrases from the skill leak into the text: the reading card uses Russian labels («Начни со слов», «Зачем сейчас», «После чтения ответь»), and the plan headings are in Russian.
- The Russian reads naturally, not as a word-for-word translation of the skill.
- An English book passage is allowed: its boundaries are verbatim in English, and the card has a «Слова» line with translations into Russian.
- The light format is switched on and recorded in the preferences.
