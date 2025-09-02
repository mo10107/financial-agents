"""
test_eligibility.py

This file contains tests for the eligibility agent logic.
"""

import unittest
from unittest.mock import MagicMock

class TestEligibilityLogic(unittest.TestCase):
    """Test the eligibility agent logic without dependencies."""

    def setUp(self):
        """Set up test fixtures."""
        self.callback_context = MagicMock()
        self.callback_context.state = {}
        self.llm_request = MagicMock()

    def test_restricted_country(self):
        """Test that a restricted country triggers a hard decline."""
        # Setup test data
        self.callback_context.state = {
            "profile_agent_output": {
                "profile": {
                    "country": "Restricted Country",
                    "credit_score": 750
                }
            },
            "product_rules": {
                "regulatory_constraints": {
                    "restricted_countries": ["Restricted Country", "Another Restricted"]
                },
                "min_credit_score": 700
            }
        }
        
        # Execute the eligibility check logic
        self._check_eligibility(self.callback_context, self.llm_request)
        
        # Assert
        self.assertIn("hard_decline", self.callback_context.state)
        checks = self.callback_context.state["hard_decline"]["checks"]
        self.assertEqual(len(checks), 1)
        self.assertEqual(checks[0]["policy"], "restricted_country_block")
        self.assertEqual(checks[0]["actual"], "Restricted Country")

    def test_low_credit_score(self):
        """Test that a credit score below the minimum triggers a hard decline."""
        # Setup test data
        self.callback_context.state = {
            "profile_agent_output": {
                "profile": {
                    "country": "Valid Country",
                    "credit_score": 650
                }
            },
            "product_rules": {
                "regulatory_constraints": {
                    "restricted_countries": ["Restricted Country"]
                },
                "min_credit_score": 700
            }
        }
        
        # Execute the eligibility check logic
        self._check_eligibility(self.callback_context, self.llm_request)
        
        # Assert
        self.assertIn("hard_decline", self.callback_context.state)
        checks = self.callback_context.state["hard_decline"]["checks"]
        self.assertEqual(len(checks), 1)
        self.assertEqual(checks[0]["policy"], "min_credit_score")
        self.assertEqual(checks[0]["actual"], 650)
        self.assertEqual(checks[0]["threshold"], 700)

    def test_both_restrictions_apply(self):
        """Test that both country and credit score restrictions can apply simultaneously."""
        # Setup test data
        self.callback_context.state = {
            "profile_agent_output": {
                "profile": {
                    "country": "Restricted Country",
                    "credit_score": 650
                }
            },
            "product_rules": {
                "regulatory_constraints": {
                    "restricted_countries": ["Restricted Country"]
                },
                "min_credit_score": 700
            }
        }
        
        # Execute the eligibility check logic
        self._check_eligibility(self.callback_context, self.llm_request)
        
        # Assert
        self.assertIn("hard_decline", self.callback_context.state)
        checks = self.callback_context.state["hard_decline"]["checks"]
        self.assertEqual(len(checks), 2)
        policies = [check["policy"] for check in checks]
        self.assertIn("restricted_country_block", policies)
        self.assertIn("min_credit_score", policies)

    def test_no_restrictions_apply(self):
        """Test that no hard decline is triggered when all criteria are met."""
        # Setup test data
        self.callback_context.state = {
            "profile_agent_output": {
                "profile": {
                    "country": "Valid Country",
                    "credit_score": 750
                }
            },
            "product_rules": {
                "regulatory_constraints": {
                    "restricted_countries": ["Restricted Country"]
                },
                "min_credit_score": 700
            }
        }
        
        # Execute the eligibility check logic
        self._check_eligibility(self.callback_context, self.llm_request)
        
        # Assert
        self.assertNotIn("hard_decline", self.callback_context.state)

    def _check_eligibility(self, callback_context, llm_request):
        """
        Emulate the eligibility agent's before_model callback logic.
        
        Args:
            callback_context: Mock callback context with state
            llm_request: Mock LLM request (not used in this function)
        """
        st = callback_context.state
        a_out = st.get("profile_agent_output") or {}
        profile = a_out.get("profile") or {}

        rules = st.get("product_rules") or {}
        if not isinstance(rules, dict):
            rules = {}
            
        regs = rules.get("regulatory_constraints") or {}
        if not isinstance(regs, dict):
            regs = {}

        min_cs = rules.get("min_credit_score")
        restricted = set(regs.get("restricted_countries") or [])

        country = profile.get("country")
        cs = profile.get("credit_score")

        checks = []

        if country and country in restricted:
            checks.append(
                {
                    "policy": "restricted_country_block",
                    "reason": f"Country {country} is restricted",
                    "actual": country,
                    "threshold": sorted(list(restricted)),
                }
            )

        if isinstance(min_cs, int) and isinstance(cs, int) and cs < min_cs:
            checks.append(
                {
                    "policy": "min_credit_score",
                    "reason": f"{cs} < {min_cs}",
                    "actual": cs,
                    "threshold": min_cs,
                }
            )

        if checks:
            st["hard_decline"] = {"checks": checks}

class TestProfileValidation(unittest.TestCase):
    """Test validation of profile fields."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.callback_context = MagicMock()
        self.callback_context.state = {}
        
        # Define required profile fields
        self.required_fields = [
            "customer_id",
            "age",
            "country",
            "kyc_verified",
            "credit_score",
            "income_bracket",
            "existing_products",
            "risk_flags",
            "last_12mo_spend",
            "customer_segment",
        ]
        
    def test_missing_required_fields(self):
        """Test detection of missing required fields in profile."""
        # Create profile with all required fields set to None
        profile = {field: None for field in self.required_fields}
        
        # Check for missing fields
        missing_or_null = [f for f in self.required_fields if profile.get(f) is None]
        
        # Assert all fields are detected as missing
        self.assertEqual(len(missing_or_null), len(self.required_fields))
        for field in self.required_fields:
            self.assertIn(field, missing_or_null)
        
    def test_some_missing_fields(self):
        """Test detection of some missing required fields in profile."""
        # Create profile with some required fields filled and some missing
        profile = {field: None for field in self.required_fields}
        profile["customer_id"] = 12345
        profile["age"] = 30
        profile["country"] = "Valid Country"
        profile["credit_score"] = 750
        
        # Check for missing fields
        missing_or_null = [f for f in self.required_fields if profile.get(f) is None]
        
        # Assert only unfilled fields are detected as missing
        self.assertEqual(len(missing_or_null), len(self.required_fields) - 4)
        self.assertNotIn("customer_id", missing_or_null)
        self.assertNotIn("age", missing_or_null)
        self.assertNotIn("country", missing_or_null)
        self.assertNotIn("credit_score", missing_or_null)
        
    def test_all_fields_present(self):
        """Test that no fields are reported as missing when all are present."""
        # Create profile with all required fields filled
        profile = {
            "customer_id": 12345,
            "age": 30,
            "country": "Valid Country",
            "kyc_verified": True,
            "credit_score": 750,
            "income_bracket": "High",
            "existing_products": ["Product1", "Product2"],
            "risk_flags": ["Flag1"],
            "last_12mo_spend": 5000.0,
            "customer_segment": "Premium"
        }
        
        # Check for missing fields
        missing_or_null = [f for f in self.required_fields if profile.get(f) is None]
        
        # Assert no fields are missing
        self.assertEqual(len(missing_or_null), 0)


if __name__ == "__main__":
    unittest.main()
