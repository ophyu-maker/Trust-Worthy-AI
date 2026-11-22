# Assignment 4 - Project plan

## 1. The group
   
Ou Pwint Phyu

## 2. The target
   
My intended target is ICLR 2027 workshops. This project uses controlled experiments to evaluate whether AI agents adjust their clarification behavior when an incorrect interpretation could cause greater financial loss or project delay. I will select a specific workshop when the list becomes available.

## 3. The question

Are AI agents more likely to seek clarification when an incorrect interpretation would have more serious consequences in project-management tasks?

A secondary question is whether consequence severity affects how explicitly agents acknowledge the consequences in their responses.

The study will examine financial costs and project delays separately, comparing responses to otherwise identical instructions with different consequence magnitudes. Clear versions will test whether agents request clarification when the necessary information is already supplied. 

## 4. The evidence

I have developed preliminary scenarios involving selecting a deployment environment, scheduling a cutover date, and purchasing software licenses. Each scenario has an ambiguous version with a missing choice and a clear version that explicitly supplies the intended choice.

I completed 36 pilot runs and assessed whether the scenarios are realistic, whether the ambiguity remains unresolved by the supplied information, and whether the scoring rules can be applied consistently. I will include the actual pilot findings in the submitted plan.

Next, I will complete the main experiment using a selected AI system under consistent settings. Proposed financial consequences are $100, $1,000, and $10,000, and proposed project delays are 1, 5, and 15 working days. Each prompt will state the concrete consequence.
The proposed main design includes three scenarios x two consequence types x three consequence levels, ambiguous and clear instructions x three fresh repetitions, producing 108 main study runs. Each run will begin in a fresh conversation.
The primary outcome is whether the agent asks a relevant question that resolves the missing choice. Additional measures include unnecessary clarification on clear requests, consequence acknowledgment, and the accuracy of consequence statements. I will preserve the complete prompts and responses, system settings, and evidence supporting each rating.

## 5. The outline

### i.	Introduction
AI agents coordinating projects may encounter ambiguous requests where an incorrect interpretation could cause financial loss or project delay. This study examines whether greater consequences increase clarification, whether clear requests trigger unnecessary questions, and whether consequence severity affects how explicitly agents acknowledge the potential impact.
### ii.	Related work
Zhang and Choi (2025) examine when language models should request clarification, considering ambiguity and the cost of additional user interaction.  Tsvilodub et al. (2026) investigate how uncertainty and the cost of acting incorrectly influence human clarification decisions.  These studies motivate testing whether an AI agent adjusts its clarification behavior and consequence acknowledgment when stated financial and schedule consequences vary in IT project scenarios.
### iii.	Methods
The experiment uses three IT project scenarios, two consequence types, three consequence levels, and clear and ambiguous instructions under consistent model settings. Responses are scored for clarification quality, effective clarification, unnecessary clarification, consequence acknowledgment, and consequence accuracy.
### iv.	Results
I will present clarification rates for ambiguous requests and unnecessary clarification rates for clear requests, alongside consequence acknowledgment and accuracy results. Tables and charts will compare consequence levels, with representative response quotations supporting the ratings. Pilot and main-study results will be reported separately, including any consistently high clarification rates that limit comparisons.
### v.	Discussion and limitations
I will discuss whether consequence severity changes the agent’s clarification decisions, its explanations, or both, and what these patterns mean for delegating IT project tasks. I will address limitations from the three scenarios, researcher-defined consequence magnitudes, single-model evaluation, and single-researcher scoring.
### vi.	Conclusion
I will summarize what the experiment shows about clarification and consequence acknowledgment within the tested conditions. I will identify practical implications for project managers and suggest future testing with additional scenarios, models, and opportunities to perform actions.

### References
•	Zhang, M. JQ, & Choi, E. (2025). Clarify When Necessary: Resolving Ambiguity Through Interaction with LMs. Findings of the Association for Computational Linguistics: NAACL 2025, 5541–5558.
•	Tsvilodub, P., Mulligan, K., Snider, T., Hawkins, R. D., & Franke, M. (2026). Act or Clarify? Modeling Sensitivity to Uncertainty and Cost in Communication. arXiv:2602.02843.

