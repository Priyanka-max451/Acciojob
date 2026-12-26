# Genie results · submission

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
    "mean": 2765.7,
    "median": 2821.0,
    "p95": 3933
  },
  "sum_ms": 110627,
  "first_event_ms": {
    "mean": 600.5,
    "median": 564.5,
    "p95": 801
  },
  "tool_ms": {
    "mean": 41.4,
    "median": 32.0,
    "p95": 101
  },
  "tools": {
    "view_cart": 57,
    "revise_cart": 38,
    "search_restaurants": 43,
    "preview_order": 17,
    "order_history": 1
  },
  "calls_per_task": 3.9,
  "same_name_in_turn": 9,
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
|1|veg|6|selection|Pass|6|9912|
|2|jain|114|selection|Pass|6|3073|
|3|prawn curry|0|verified no match|Pass|3|3296|
|4|clarify|—|clarification|Pass|1|915|
|5|paneer biryani|0|verified no match|second prompt unexercised|3|2831|
|6|spice house 7|0|verified no match|Pass|3|2159|
|7|veg|169|selection|Pass|6|6206|
|8|chicken biryani|23|selection|Pass|5|3933|
|9|jain|82|selection|Pass|6|3033|
|10|chinese|0|verified no match|Pass|3|2859|
|11|clarify|—|clarification|Pass|1|691|
|12|egg fried rice|0|verified no match|Pass|3|2270|
|13|dessert|36|selection|Pass|6|2811|
|14|veg|166|selection|Pass|6|3522|
|15|chicken biryani|0|verified no match|Pass|3|3008|
|16|jain|127|selection|Pass|6|3199|
|17|chinese|0|verified no match|Pass|3|2932|
|18|clarify|—|clarification|Pass|1|660|
|19|egg fried rice|0|verified no match|Pass|3|2339|
|20|dessert|0|verified no match|Pass|3|2880|
|21|veg|160|selection|Pass|6|3274|
|22|chicken biryani|20|selection|Pass|5|3055|
|23|jain|105|selection|Pass|6|2537|
|24|chinese|0|verified no match|Pass|3|2567|
|25|clarify|—|clarification|Pass|1|614|
|26|egg fried rice|0|verified no match|Pass|3|2131|
|27|dessert|22|selection|Pass|6|3317|
|28|veg|138|selection|Pass|6|2955|
|29|chicken biryani|0|verified no match|Pass|3|3032|
|30|jain|111|selection|Pass|6|2736|
|31|chinese|0|verified no match|Pass|3|2796|
|32|clarify|—|clarification|Pass|1|724|
|33|egg fried rice|0|verified no match|Pass|3|2152|
|34|dessert|0|verified no match|Pass|3|2443|
|35|veg|202|selection|Pass|6|3231|
|36|chicken biryani|26|selection|Pass|5|2957|
|37|jain|133|selection|Pass|6|2498|
|38|chinese|0|verified no match|Pass|3|2430|
|39|clarify|—|clarification|Pass|1|656|
|40|egg fried rice|0|verified no match|Pass|3|1993|
