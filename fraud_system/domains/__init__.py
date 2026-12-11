"""Registry of business domains.

To add a new domain:
  1. write fraud_system/domains/<name>.py with a build_levels(canon, settings) function
  2. write config/<name>.yaml (fields, settings, rules, explanations)
  3. register it below
"""
from . import bank, inventory, procurement, sales

DOMAINS = {
    "sales": sales,
    "procurement": procurement,
    "inventory": inventory,
    "bank": bank,
}
