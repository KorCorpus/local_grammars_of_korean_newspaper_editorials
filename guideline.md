# Annotation guideline

Final version (1.0.0). The LLM was given these rules in Korean; this is an English version with the original Korean markers.

## Procedure

1. Read every editorial in full, from beginning to end. Do not annotate by search, regular expressions or scripts.
2. Dates and newspapers are hidden. Do not guess the period, and apply the same criteria with the same care to old and recent texts.
3. Assign one genre to each text. Annotate forms and responsibility attribution only in editorials and commentaries.
4. Record every instance. If a form occurs three times in a sentence, record it three times.
5. Copy the marker (forms) or the target (responsibility attribution) exactly as it is written in the sentence. Leave the target empty if it is not named in the sentence.
6. Record the speaker of each instance: `writer`, `quoted` or `reported`.
7. If a form spans several lines, record it on the line where it is completed.

## Genres

| Genre | Criterion |
|---|---|
| `editorial` | Prose that argues the position of the writer or the newspaper, including contributed opinion pieces |
| `commentary` | Explanatory or lecture-style prose in the editorial column |
| `verse` | Text in verse |
| `short_comments` | Collection of several brief comments |
| `translation` | Reprinted translation from another newspaper or a foreign text. If the writer's own argument is added, it is an `editorial` |
| `other` | News report, advertisement, fiction, miscellany, law, reprinted speech, or no body text |

## Forms

| Code | Category | Pattern | Elements |
|---|---|---|---|
| G01 | Evaluative assertion | [target clause] + 것은/일이 + [evaluative expression] | target, evaluative expression, marker |
| G02 | Obligation and prohibition | [act] + -어야/-지 않으면 안/-어서는 안/할 때다 | agent, act, deontic marker |
| G03 | Wish and request | [content] + 바라-/원ᄒᆞ-/要求/(하)라 | addressee, content, performative marker |
| G04 | Rhetorical question | [proposition] + interrogative (엇지 ~리오, 어찌 ~랴, -는가, -겠나) | proposition, interrogative marker |
| G05 | Inevitability of judgement | [content] + -지 않을 수 없-/아니할 수 없-/-ㄹ 수밖에 없- | content, double negation or inevitability marker |
| G06 | Causation | [cause], [effect] + ᄭᆞᄃᆞᆰ/인연ᄒᆞ야/因하야/때문/초래/그러므로 | cause, effect, connective marker |
| G07 | Hypothesis and warning | 만일/萬一 [condition] + 면/ㄹ진대 [consequence], -었다면 … -었을 것 | condition, consequence |
| G08 | Concession and turn | [concession] + 勿論/-거니와/ㄹ지라도/-는데도 + [turn] | conceded content, marker, claim |
| G09 | Correction, addition and restriction | [A] 아니라/뿐 아니라/不過/만으로는 + [B] | negated or restricted item, alternative or added item |
| G10 | Redefinition | [referent] + 意味/말이다/셈이다/라 할 수 있다 | referent, redefinition, interpretive predicate |
| G11 | Evidence and authority | [source or observation] + 보건ᄃᆡ/보면/依하면/論한바와가티/-더라 | source or observation, marker, judgement |
| G12 | Focusing the issue | [issue/responsibility/要는] + [content or location] + 이다/에 있다 | focus word, content |

### Boundary rules

- **G06**: two states of affairs, a cause and an effect, are linked by a connective marker. Sentence-initial 이런고로, 그러므로 and 이러므로 count if they take the preceding content as a cause. -니, -아/어 and -즉 that express only sequence or background do not count. Hypothetical -즉 is G07. -니 that gives the reason for a claim also counts as G06 if the result clause contains a form such as obligation or a rhetorical question.
- **G10 and G01**: G10 restates a referent as another category or meaning (~은 ~는 셈이다, ~라는 뜻이다, ~는 범죄 행위다). G01 asserts good or bad, right or wrong, or importance with an evaluative expression (안쓰럽다, 앗갑도다, 어이가 없다, 의의가 크다). ~는 일이다 and ~는 처사다 are G01 after an evaluative expression (한심한 일) and G10 if they characterise the act (국법을 능멸하는 일). Do not record both.
- **G12**: requires a marker that puts the issue or its locus in focus (문제는, 要컨대, 要는, 원인은 ~에 있다, 급선무는, 과제이다). Simple lists and subheadings do not count.
- **G08**: the concession and the turn are in the same line (-지만, -거니와, 勿論 …나, -ㄹ지라도, -는데도). A sentence-initial conjunction alone (그러나, 하지만, 그런데, 그럼에도) does not count. Such instances that were recorded are flagged in the data.
- **G04**: a question to which the writer does not expect an answer, including questions the writer goes on to answer. A question inside a quotation has the speaker `quoted`.
- **G02 and G03**: 필요하다 is G02. Imperative -ㄹ지어다 and hortative -하자 are G03.
- Titles and subheadings are annotated if they contain a form. A repeated title is annotated once.

## Responsibility attribution

A sentence that assigns responsibility for a problem, result, fault or merit to a particular target, or denies it. Sentences that only demand an act without assigning responsibility, and evaluations or causal statements without a target, do not count.

| Code | Type |
|---|---|
| R1 | Direct description of an act that constitutes a fault or merit, without a link to a result |
| R2 | The act is linked to a result in a causal clause |
| R3 | The act is characterised or evaluated (~은 ~이다) |
| R4 | Link through an attribution noun such as 책임, 탓, 죄 or 공 |
| R5 | The cause or locus is specified (~에 있다, ~에 달렸다) |
| R6 | Embedded in a noun phrase ([who committed the fault] + target) |
| R7 | Conditional or counterfactual attribution |
| R8 | Self-inflicted outcome |
| R9 | Accusing question |
| R10 | Denial of the attribution, or reassignment to another target |
| R11 | Metaphor |
| R12 | Demand to bear responsibility, such as compensation or resignation |
| H | Self-reproach or confession |

A frame that fits no category is recorded as `other:` with a short label.
