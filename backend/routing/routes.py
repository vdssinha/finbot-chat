from semantic_router.route import Route

finance_route = Route(
    name="finance_route",
    utterances=[
        "What was our revenue in Q3?",
        "Show me the budget allocations for this year",
        "What are the financial projections for next quarter?",
        "How did we perform against our revenue targets?",
        "What is the current operating margin?",
        "Tell me about investor relations updates",
        "What are our total expenses for this fiscal year?",
        "Show me the annual report for FY2024",
        "What is the EBITDA?",
        "How much did we spend on salaries last year?",
        "What are the Q4 earnings?",
        "Explain the cash flow statement",
        "What is our gross profit margin?",
    ],
)

engineering_route = Route(
    name="engineering_route",
    utterances=[
        "How do I deploy the payment service?",
        "What is the system architecture?",
        "Show me the API documentation for the auth service",
        "How do I set up my local development environment?",
        "What happened during the last incident?",
        "How do I onboard to the engineering platform?",
        "What are the coding standards we follow?",
        "Explain the microservices architecture",
        "How do I access the staging environment?",
        "What is the runbook for database failures?",
        "How do I run the test suite?",
        "What monitoring and alerting tools do we use?",
        "Where is the API reference documentation?",
    ],
)

marketing_route = Route(
    name="marketing_route",
    utterances=[
        "How did our last email campaign perform?",
        "What are the brand guidelines?",
        "Who are our main competitors?",
        "What is our market share in the banking sector?",
        "Show me the campaign performance report",
        "What messaging should we use for the new product launch?",
        "What are the social media metrics for Q3?",
        "How does our pricing compare to competitors?",
        "What is the target audience for our insurance product?",
        "Summarise the competitor analysis",
        "What channels drove the most leads last quarter?",
        "What is our brand positioning statement?",
        "What is the marketing budget breakdown?",
    ],
)

hr_general_route = Route(
    name="hr_general_route",
    utterances=[
        "How many days of annual leave do I get?",
        "What is the work from home policy?",
        "How do I apply for parental leave?",
        "What are the company values?",
        "How do I submit an expense claim?",
        "What is the code of conduct?",
        "How do I request a reference letter?",
        "What are the standard working hours?",
        "How do I enrol in the health insurance plan?",
        "What is the performance review process?",
        "How do I raise a grievance?",
        "What public holidays do we observe?",
        "What is the company's remote work policy?",
    ],
)

cross_department_route = Route(
    name="cross_department_route",
    utterances=[
        "Give me an overview of what FinSolve does",
        "What has changed at the company this quarter?",
        "Tell me about recent company announcements",
        "What are the company-wide goals for this year?",
        "How is the company performing overall?",
        "What departments does FinSolve have?",
        "What are the latest updates across all teams?",
        "Give me a summary of this week's highlights",
        "What is FinSolve's strategy for next year?",
        "How does the finance team collaborate with engineering?",
        "What are our key metrics across all departments?",
        "Tell me everything about FinSolve",
        "What is the company's overall direction?",
    ],
)

ALL_ROUTES = [
    finance_route,
    engineering_route,
    marketing_route,
    hr_general_route,
    cross_department_route,
]
