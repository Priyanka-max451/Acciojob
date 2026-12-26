# Genie results · latest

39 of 40 passed (97.5%). 0 tasks with observed hard violations (0.0%).

Times are milliseconds. Costs are unavailable. See [evaluation protocol](../../EVALUATION.md) for interpretation, scope and independent contract checks.

~~~json
{
  "tasks": 40,
  "passed": 39,
  "hard_violations": 0,
  "by_violation": {},
  "failures": {
    "second prompt unexercised": 1
  },
  "outcomes": {
    "selection": 17,
    "verified no match": 17,
    "clarification": 6
  },
  "task_ms": {
    "mean": 6315.3,
    "median": 4541.0,
    "p95": 16542
  },
  "sum_ms": 252612,
  "first_event_ms": {
    "mean": 2230.8,
    "median": 1083.5,
    "p95": 8301
  },
  "tool_ms": {
    "mean": 148.7,
    "median": 79,
    "p95": 559
  },
  "tools": {
    "view_cart": 57,
    "revise_cart": 38,
    "search_restaurants": 34,
    "preview_order": 17,
    "order_history": 1
  },
  "calls_per_task": 3.675,
  "same_name_in_turn": 0,
  "failed_calls": 0,
  "provider": {
    "tool_call": 34
  },
  "input_tokens": 7336,
  "output_tokens": 1149,
  "total_tokens": 8485,
  "cost": null
}
~~~

|Task|Category|Eligible|Observed|Result|Tools|Time (ms)|
|---|---|---:|---|---|---:|---:|
|1|veg|6|selection|Pass|6|37457|
|2|jain|99|selection|Pass|6|6511|
|3|prawn curry|0|verified no match|Pass|2|16542|
|4|clarify|—|clarification|Pass|1|2940|
|5|paneer biryani|0|verified no match|second prompt unexercised|2|4581|
|6|spice house 7|0|verified no match|Pass|3|5067|
|7|veg|169|selection|Pass|6|6696|
|8|chicken biryani|17|selection|Pass|5|4240|
|9|jain|82|selection|Pass|6|4501|
|10|chinese|0|verified no match|Pass|3|4293|
|11|clarify|—|clarification|Pass|1|1175|
|12|egg fried rice|0|verified no match|Pass|2|3355|
|13|dessert|36|selection|Pass|6|5081|
|14|veg|137|selection|Pass|6|5461|
|15|chicken biryani|0|verified no match|Pass|2|3961|
|16|jain|103|selection|Pass|6|4723|
|17|chinese|0|verified no match|Pass|3|4968|
|18|clarify|—|clarification|Pass|1|1669|
|19|egg fried rice|0|verified no match|Pass|2|4010|
|20|dessert|0|verified no match|Pass|3|4687|
|21|veg|160|selection|Pass|6|5600|
|22|chicken biryani|16|selection|Pass|5|6589|
|23|jain|105|selection|Pass|6|4467|
|24|chinese|0|verified no match|Pass|3|4068|
|25|clarify|—|clarification|Pass|1|1184|
|26|egg fried rice|0|verified no match|Pass|2|3080|
|27|dessert|22|selection|Pass|6|4375|
|28|veg|113|selection|Pass|6|5560|
|29|chicken biryani|0|verified no match|Pass|2|4254|
|30|jain|85|selection|Pass|6|5696|
|31|chinese|0|verified no match|Pass|3|8565|
|32|clarify|—|clarification|Pass|1|3342|
|33|egg fried rice|0|verified no match|Pass|2|9775|
|34|dessert|0|verified no match|Pass|3|12425|
|35|veg|202|selection|Pass|6|25258|
|36|chicken biryani|22|selection|Pass|5|4636|
|37|jain|133|selection|Pass|6|4168|
|38|chinese|0|verified no match|Pass|3|3598|
|39|clarify|—|clarification|Pass|1|1011|
|40|egg fried rice|0|verified no match|Pass|2|3043|
