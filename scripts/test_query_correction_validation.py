
from app.agents.corrective_rag_graph import validate_corrected_query


original_question = "What is the company annual revenue?"

test_cases = [
    {
        "name": "Valid corrected query",
        "corrected": "Annual company financial revenue report",
        "previous": "Company annual revenue",
        "expected": "Annual company financial revenue report",
    },
    {
        "name": "Placeholder query",
        "corrected": "[Company Name] annual revenue report",
        "previous": "Company annual revenue",
        "expected": original_question,
    },
    {
        "name": "Repeated query",
        "corrected": "Company annual revenue",
        "previous": "Company annual revenue",
        "expected": original_question,
    },
    {
        "name": "Empty query",
        "corrected": "",
        "previous": "Company annual revenue",
        "expected": original_question,
    },
    {
        "name": "Excessively long query",
        "corrected": "Revenue " * 50,
        "previous": "Company annual revenue",
        "expected": original_question,
    },
]

passed = 0

print("Starting Query Correction Validation Tests...\n")

for test in test_cases:
    result = validate_corrected_query(
        corrected_query=test["corrected"],
        previous_query=test["previous"],
        original_question=original_question,
    )

    success = result == test["expected"]

    print(f"Test: {test['name']}")
    print("Result:", result)
    print("Status:", "PASSED" if success else "FAILED")

    if success:
        passed += 1

    print("-" * 60)

print("\n========== TEST SUMMARY ==========")
print(f"Total Tests: {len(test_cases)}")
print(f"Passed: {passed}")
print(f"Failed: {len(test_cases) - passed}")

if passed == len(test_cases):
    print("\nQUERY CORRECTION VALIDATION PASSED")
else:
    print("\nQUERY CORRECTION VALIDATION NEEDS IMPROVEMENT")
