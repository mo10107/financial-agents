"""
eligibility_logic.py

This file demonstrates the core eligibility agent logic without dependencies.
"""

def check_eligibility(profile, product_rules):
    """
    Check profile against product eligibility rules.
    Returns a list of failed checks if any constraints are violated.
    
    Args:
        profile (dict): The customer profile with fields like country and credit_score
        product_rules (dict): Product eligibility rules with fields like min_credit_score
                            and regulatory_constraints.restricted_countries
                            
    Returns:
        list: A list of constraint violations, each containing policy, reason, actual value and threshold
    """
    # Safety checks for input types
    if not isinstance(profile, dict):
        profile = {}
    if not isinstance(product_rules, dict):
        product_rules = {}
        
    # Extract regulatory constraints if they exist
    regs = product_rules.get("regulatory_constraints") or {}
    if not isinstance(regs, dict):
        regs = {}

    # Get constraint values
    min_cs = product_rules.get("min_credit_score")
    restricted = set(regs.get("restricted_countries") or [])
    
    # Get profile values
    country = profile.get("country")
    cs = profile.get("credit_score")
    
    # Track any constraint violations
    checks = []
    
    # Check country restrictions
    if country and country in restricted:
        checks.append(
            {
                "policy": "restricted_country_block",
                "reason": f"Country {country} is restricted",
                "actual": country,
                "threshold": sorted(list(restricted)),
            }
        )
    
    # Check credit score minimum
    if isinstance(min_cs, int) and isinstance(cs, int) and cs < min_cs:
        checks.append(
            {
                "policy": "min_credit_score",
                "reason": f"{cs} < {min_cs}",
                "actual": cs,
                "threshold": min_cs,
            }
        )
    
    return checks


def get_eligibility_decision(profile, product_rules):
    """
    Get an eligibility decision for a profile against product rules.
    
    Args:
        profile (dict): The customer profile
        product_rules (dict): Product eligibility rules
        
    Returns:
        dict: The eligibility decision with status and any constraint violations
    """
    checks = check_eligibility(profile, product_rules)
    
    if checks:
        return {
            "status": "DECLINED",
            "reason": "Hard constraint violation",
            "checks": checks
        }
    else:
        return {
            "status": "ELIGIBLE",
            "reason": "No hard constraint violations"
        }


if __name__ == "__main__":
    # Example usage
    customer_profile = {
        "customer_id": 123456,
        "age": 35,
        "country": "US",
        "kyc_verified": True,
        "credit_score": 680,
        "income_bracket": "Medium",
        "existing_products": ["Checking", "Savings"],
        "risk_flags": [],
        "last_12mo_spend": 15000,
        "customer_segment": "Standard"
    }
    
    product_requirements = {
        "min_credit_score": 700,
        "regulatory_constraints": {
            "restricted_countries": ["IR", "NK", "CU"]
        }
    }
    
    # Check eligibility
    decision = get_eligibility_decision(customer_profile, product_requirements)
    
    # Display the result
    print("Eligibility Check Result:")
    print(f"Status: {decision['status']}")
    print(f"Reason: {decision['reason']}")
    
    if decision.get("checks"):
        print("\nConstraint Violations:")
        for check in decision["checks"]:
            print(f"- Policy: {check['policy']}")
            print(f"  Reason: {check['reason']}")
            print(f"  Actual: {check['actual']}")
            print(f"  Threshold: {check['threshold']}")
