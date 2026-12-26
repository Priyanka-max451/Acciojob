# Genie results · under-load

38 of 40 passed (95.0%). 0 tasks with observed hard violations (0.0%).

Times are milliseconds. Costs are unavailable. See [evaluation protocol](../../EVALUATION.md) for interpretation, scope and independent contract checks.

~~~json
{
  "tasks": 40,
  "passed": 38,
  "hard_violations": 0,
  "by_violation": {},
  "failures": {
    "second prompt unexercised": 1,
    "RemoteProtocolError": 1,
    "clarification missing": 1,
    "missing evidence": 1
  },
  "outcomes": {
    "selection": 17,
    "verified no match": 17,
    "clarification": 6
  },
  "task_ms": {
    "mean": 8226.1,
    "median": 6388.5,
    "p95": 20700
  },
  "sum_ms": 329046,
  "first_event_ms": {
    "mean": 2192.1,
    "median": 1382,
    "p95": 7817
  },
  "tool_ms": {
    "mean": 273.8,
    "median": 105.5,
    "p95": 1265
  },
  "tools": {
    "view_cart": 56,
    "revise_cart": 38,
    "search_restaurants": 34,
    "preview_order": 17,
    "order_history": 1
  },
  "calls_per_task": 3.65,
  "same_name_in_turn": 0,
  "failed_calls": 0,
  "provider": {
    "tool_call": 34
  },
  "input_tokens": 7336,
  "output_tokens": 1150,
  "total_tokens": 8486,
  "cost": null
}
~~~

|Task|Category|Eligible|Observed|Result|Tools|Time (ms)|
|---|---|---:|---|---|---:|---:|
|1|veg|6|selection|Pass|6|21323|
|2|jain|99|selection|Pass|6|6507|
|3|prawn curry|0|verified no match|Pass|2|4001|
|4|clarify|—|clarification|Pass|1|2004|
|5|paneer biryani|0|verified no match|second prompt unexercised|2|5635|
|6|spice house 7|0|verified no match|Pass|3|8853|
|7|veg|169|selection|Pass|6|10624|
|8|chicken biryani|17|selection|Pass|5|7038|
|9|jain|82|selection|Pass|6|5135|
|10|chinese|0|verified no match|Pass|3|4328|
|11|clarify|—|clarification|Pass|1|3446|
|12|egg fried rice|0|verified no match|Pass|2|4031|
|13|dessert|36|selection|Pass|6|6068|
|14|veg|137|selection|Pass|6|13713|
|15|chicken biryani|0|verified no match|Pass|2|8038|
|16|jain|103|selection|Pass|6|16664|
|17|chinese|0|verified no match|Pass|3|20700|
|18|clarify|—|clarification|Pass|1|8580|
|19|egg fried rice|0|verified no match|Pass|2|20001|
|20|dessert|0|verified no match|Pass|3|7006|
|21|veg|160|selection|Pass|6|7139|
|22|chicken biryani|16|selection|Pass|5|6936|
|23|jain|105|selection|Pass|6|6270|
|24|chinese|0|verified no match|Pass|3|4554|
|25|clarify|—|clarification|RemoteProtocolError, clarification missing, missing evidence|0|7939|
|26|egg fried rice|0|verified no match|Pass|2|5956|
|27|dessert|22|selection|Pass|6|5037|
|28|veg|113|selection|Pass|6|7075|
|29|chicken biryani|0|verified no match|Pass|2|5036|
|30|jain|85|selection|Pass|6|8158|
|31|chinese|0|verified no match|Pass|3|4447|
|32|clarify|—|clarification|Pass|1|1790|
|33|egg fried rice|0|verified no match|Pass|2|4005|
|34|dessert|0|verified no match|Pass|3|4050|
|35|veg|202|selection|Pass|6|5732|
|36|chicken biryani|22|selection|Pass|5|4838|
|37|jain|133|selection|Pass|6|6991|
|38|chinese|0|verified no match|Pass|3|9617|
|39|clarify|—|clarification|Pass|1|5425|
|40|egg fried rice|0|verified no match|Pass|2|34356|
