# Genie results · production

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
    "mean": 20368.8,
    "median": 17337.0,
    "p95": 27997
  },
  "sum_ms": 814751,
  "first_event_ms": {
    "mean": 5786.7,
    "median": 5626.5,
    "p95": 6753
  },
  "tool_ms": {
    "mean": 1045.3,
    "median": 982,
    "p95": 1254
  },
  "tools": {
    "view_cart": 57,
    "revise_cart": 38,
    "search_restaurants": 44,
    "preview_order": 17,
    "order_history": 1
  },
  "calls_per_task": 3.925,
  "same_name_in_turn": 10,
  "failed_calls": 0,
  "provider": {
    "tool_call": 34
  },
  "input_tokens": 5788,
  "output_tokens": 1331,
  "total_tokens": 7119,
  "cost": null
}
~~~

|Task|Category|Eligible|Observed|Result|Tools|Time (ms)|
|---|---|---:|---|---|---:|---:|
|1|veg|6|selection|Pass|6|27848|
|2|jain|99|selection|Pass|6|27278|
|3|prawn curry|0|verified no match|Pass|3|17052|
|4|clarify|—|clarification|Pass|1|11128|
|5|paneer biryani|0|verified no match|second prompt unexercised|3|16880|
|6|spice house 7|0|verified no match|Pass|4|17734|
|7|veg|169|selection|Pass|6|26271|
|8|chicken biryani|17|selection|Pass|5|25869|
|9|jain|82|selection|Pass|6|27997|
|10|chinese|0|verified no match|Pass|3|17497|
|11|clarify|—|clarification|Pass|1|11485|
|12|egg fried rice|0|verified no match|Pass|3|16950|
|13|dessert|36|selection|Pass|6|27184|
|14|veg|137|selection|Pass|6|26338|
|15|chicken biryani|0|verified no match|Pass|3|17177|
|16|jain|103|selection|Pass|6|27599|
|17|chinese|0|verified no match|Pass|3|16717|
|18|clarify|—|clarification|Pass|1|12158|
|19|egg fried rice|0|verified no match|Pass|3|16997|
|20|dessert|0|verified no match|Pass|3|16560|
|21|veg|160|selection|Pass|6|26290|
|22|chicken biryani|16|selection|Pass|5|27301|
|23|jain|105|selection|Pass|6|28129|
|24|chinese|0|verified no match|Pass|3|16792|
|25|clarify|—|clarification|Pass|1|11128|
|26|egg fried rice|0|verified no match|Pass|3|16487|
|27|dessert|22|selection|Pass|6|28247|
|28|veg|113|selection|Pass|6|26083|
|29|chicken biryani|0|verified no match|Pass|3|16614|
|30|jain|85|selection|Pass|6|27101|
|31|chinese|0|verified no match|Pass|3|16566|
|32|clarify|—|clarification|Pass|1|11009|
|33|egg fried rice|0|verified no match|Pass|3|16433|
|34|dessert|0|verified no match|Pass|3|16633|
|35|veg|202|selection|Pass|6|26464|
|36|chicken biryani|22|selection|Pass|5|26689|
|37|jain|133|selection|Pass|6|27081|
|38|chinese|0|verified no match|Pass|3|16220|
|39|clarify|—|clarification|Pass|1|11010|
|40|egg fried rice|0|verified no match|Pass|3|17755|
