# Introduction

Borrowing a method across fields involves deciding which relation carries over and how to test it in the new setting. An analogy can suggest what to measure, which assumptions to examine and when the proposed method should fail. Citation research has found an association between scientific impact and combining familiar references with some atypical ones. That association motivates studying the formulation of specific transfers, whose scientific value depends on evidence from the target setting [@uzzi2013].

## Direction determines the research question

FieldShifter gives the two fields different roles. The source contributes a candidate method or explanatory relation. The target supplies the problem, the setting and the standards for evidence. Logistics applied to negotiation could ask whether agenda order changes which issues receive attention under a deadline. Negotiation applied to logistics could ask how eliciting preferences from competing parties changes the allocation of delivery windows. This example illustrates why reversing a pair changes both the research question and the measurements needed to answer it.

This distinction follows structure-mapping theory, which treats analogy as a mapping from a base to a target that prioritizes connected systems of relations [@gentner1983]. A FieldShifter draft makes that mapping inspectable in prose. For example, a reviewer can ask whether prioritization under scarcity carries over when queue position becomes agenda position, and whether a deadline has comparable consequences in the two settings. The answer determines whether the analogy is specific enough to guide a test.

## Prior work on finding and proposing transfers

In scientific literature retrieval, SOLVENT annotates the purpose and mechanism of published research abstracts and ranks candidate analogies for a query. Chan and colleagues compared its results with a text-retrieval baseline. An analogical search study by Kang and colleagues observed how researchers used retrieved papers to develop ideas for their own problems. Through think-aloud sessions, the authors examined which levels of abstraction made an analogy useful for adaptation [@chan2018solvent; @kang2022analogical]. Both approaches take a concrete problem or query as input and supply published work that researchers can inspect.

The unit of transfer can also be a passage or an idea. O'Brien and colleagues created a paired scientific text dataset for neuroscience and developmental bioelectricity. They compared two language-model approaches through human assessment of translated passages [@obrien2024]. SciMON begins with a research problem or goal, retrieves related publications and revises candidate directions after checking for overlap with the literature. Its evaluation examines novelty and technical depth at the idea level [@wang2024scimon].

Evidence can change as an idea moves from a written proposal to implementation. Si and colleagues found that blinded expert reviewers gave model-generated NLP research proposals higher novelty ratings than expert-written proposals. In a follow-up, researchers implemented assigned ideas and independent experts evaluated the resulting projects. Scores fell more for model-generated proposals between those two stages. Judgments about the novelty of a written plan and the quality of its implementation therefore merit separate endpoints [@si2025ideation; @si2026execution].

## The FieldShifter corpus

FieldShifter takes an ordered pair of field descriptions as the unit of generation. The same workflow asks how a source field applies to a target field and develops its response into hypotheses, methods and a proposed program of work. Requiring an artifact at each stage makes it possible to examine how a draft states a relation, carries it into a study design and incorporates it into a funding plan.

Enumerating the full roster gives each field the same number of assignments in the source and target roles and includes both directions of each cross-field comparison. Self-pairs show what the same workflow writes when the two roles receive the same description. The analysis asks how much the resulting lengths vary by pair type, direction and field role. Testability and scientific plausibility are separate questions addressed in the proposed evaluation design.
