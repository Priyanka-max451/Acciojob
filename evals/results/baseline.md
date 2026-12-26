# Genie results · baseline

32 of 40 passed (80.0%). 0 tasks with observed hard violations (0.0%).

Times are milliseconds. Costs are unavailable. See [evaluation protocol](../../EVALUATION.md) for interpretation, scope and independent contract checks.

~~~json
{
  "tasks": 40,
  "passed": 32,
  "hard_violations": 0,
  "by_violation": {},
  "failures": {
    "missed eligible match": 6,
    "second prompt unexercised": 1,
    "RemoteProtocolError": 1,
    "missing evidence": 1
  },
  "outcomes": {
    "selection": 11,
    "no suggestions": 6,
    "verified no match": 17,
    "clarification": 6
  },
  "task_ms": {
    "mean": 10283.9,
    "median": 5345.0,
    "p95": 28157
  },
  "sum_ms": 411357,
  "first_event_ms": {
    "mean": 3633.6,
    "median": 1342.5,
    "p95": 4663
  },
  "tool_ms": {
    "mean": 367.5,
    "median": 111,
    "p95": 1381
  },
  "tools": {
    "view_cart": 51,
    "revise_cart": 32,
    "search_restaurants": 34,
    "preview_order": 11,
    "order_history": 1
  },
  "calls_per_task": 3.225,
  "same_name_in_turn": 0,
  "failed_calls": 0,
  "provider": {
    "tool_call": 34
  },
  "input_tokens": null,
  "output_tokens": null,
  "total_tokens": 8477,
  "cost": null
}
~~~

|Task|Category|Eligible|Observed|Result|Tools|Time (ms)|
|---|---|---:|---|---|---:|---:|
|1|veg|6|selection|Pass|6|84989|
|2|jain|99|no suggestions|missed eligible match|3|4265|
|3|prawn curry|0|verified no match|Pass|2|4801|
|4|clarify|—|clarification|Pass|1|1907|
|5|paneer biryani|0|verified no match|second prompt unexercised|2|5432|
|6|spice house 7|0|verified no match|Pass|3|4733|
|7|veg|169|selection|Pass|6|5405|
|8|chicken biryani|17|selection|Pass|5|14354|
|9|jain|82|no suggestions|missed eligible match|3|8104|
|10|chinese|0|verified no match|Pass|3|4548|
|11|clarify|—|clarification|Pass|1|1627|
|12|egg fried rice|0|verified no match|Pass|2|3639|
|13|dessert|36|selection|Pass|6|44589|
|14|veg|137|selection|Pass|6|11543|
|15|chicken biryani|0|verified no match|Pass|2|4137|
|16|jain|103|no suggestions|missed eligible match|3|3928|
|17|chinese|0|verified no match|Pass|3|4348|
|18|clarify|—|clarification|Pass|1|1067|
|19|egg fried rice|0|verified no match|Pass|2|3640|
|20|dessert|0|verified no match|Pass|3|10823|
|21|veg|160|selection|RemoteProtocolError, missing evidence|6|27978|
|22|chicken biryani|16|selection|Pass|5|18825|
|23|jain|105|no suggestions|missed eligible match|3|5753|
|24|chinese|0|verified no match|Pass|3|4284|
|25|clarify|—|clarification|Pass|1|2885|
|26|egg fried rice|0|verified no match|Pass|2|4759|
|27|dessert|22|selection|Pass|6|5055|
|28|veg|113|selection|Pass|6|5328|
|29|chicken biryani|0|verified no match|Pass|2|7020|
|30|jain|85|no suggestions|missed eligible match|3|5787|
|31|chinese|0|verified no match|Pass|3|28157|
|32|clarify|—|clarification|Pass|1|3248|
|33|egg fried rice|0|verified no match|Pass|2|19572|
|34|dessert|0|verified no match|Pass|3|5362|
|35|veg|202|selection|Pass|6|5573|
|36|chicken biryani|22|selection|Pass|5|9253|
|37|jain|133|no suggestions|missed eligible match|3|5625|
|38|chinese|0|verified no match|Pass|3|13398|
|39|clarify|—|clarification|Pass|1|1265|
|40|egg fried rice|0|verified no match|Pass|2|4351|
