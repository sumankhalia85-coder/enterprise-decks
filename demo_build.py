"""
Deck Engine — Offline Demo Builder
Generates a complete sample PPTX without requiring OpenAI or FastAPI.
Uses all the same deterministic rendering engines.
"""
import sys
import os
sys.path.insert(0, '/home/claude/deck_engine')

# Initialize DB first
from database.schema import init_db
init_db()

from database.synthetic_data import seed_synthetic_data, get_kpi_summary, get_dataset
seed_synthetic_data()

from engines.brand_engine import get_theme
from engines.chart_engine import build_chart_config_from_data
from engines.deck_builder import build_deck

# ── Sample Deck JSON (mimics what LLM would generate) ─────────────────────────

def build_sample_investor_deck():
    kpis = get_kpi_summary()
    revenue_data = get_dataset("revenue_by_region")[:6]
    customer_data = get_dataset("customer_metrics")
    arr_data = get_dataset("monthly_arr")
    product_data = get_dataset("product_mix")

    # Revenue chart: quarterly by region (simplified to top 3 regions)
    revenue_chart = {
        "type": "column",
        "title": "Quarterly Revenue by Region ($M)",
        "categories": [d["period"] for d in revenue_data[-4:]],
        "series": [
            {"name": "North America", "values": [round(d["North America"] / 1e6, 1) for d in revenue_data[-4:]]},
            {"name": "Europe", "values": [round(d["Europe"] / 1e6, 1) for d in revenue_data[-4:]]},
            {"name": "APAC", "values": [round(d["APAC"] / 1e6, 1) for d in revenue_data[-4:]]},
        ]
    }

    arr_chart = {
        "type": "line",
        "title": "Monthly ARR Growth ($M)",
        "categories": [d["month"] for d in arr_data],
        "series": [
            {"name": "ARR ($M)", "values": [round(d["arr"] / 1e6, 1) for d in arr_data]},
        ]
    }

    customer_chart = {
        "type": "column",
        "title": "Customer Growth — New vs. Churned",
        "categories": [d["period"] for d in customer_data[-6:]],
        "series": [
            {"name": "New Customers", "values": [d["new_customers"] for d in customer_data[-6:]]},
            {"name": "Churned", "values": [d["churned"] for d in customer_data[-6:]]},
        ]
    }

    product_chart = {
        "type": "pie",
        "title": "Revenue Mix by Product",
        "categories": [d["product"] for d in product_data],
        "series": [
            {"name": "Revenue", "values": [d["revenue"] for d in product_data]},
        ]
    }

    deck_json = {
        "title": "Acme SaaS — Series B Investor Presentation",
        "subtitle": "Confidential | February 2025",
        "slides": [
            {
                "type": "cover",
                "title": "Acme SaaS — Series B Investor Presentation",
                "subtitle": "Redefining Enterprise Workflow Automation",
                "meta": "Confidential · February 2025",
                "right_content": "We're raising $50M to accelerate GTM expansion, international growth, and product R&D as we scale toward $200M ARR."
            },
            {
                "type": "kpi",
                "title": "Key Business Metrics at a Glance",
                "stats": [
                    {"value": kpis["arr_formatted"], "label": "Annual Recurring Revenue"},
                    {"value": f"+{kpis['avg_growth_pct']}%", "label": "YoY Growth Rate"},
                    {"value": f"{kpis['nrr']}%", "label": "Net Revenue Retention"},
                    {"value": f"{kpis['customers']:,}", "label": "Enterprise Customers"},
                ],
                "notes": "All figures as of Q4 2024. Unaudited."
            },
            {
                "type": "section_divider",
                "section_num": 1,
                "title": "The Opportunity",
                "subtitle": "A $45B market with fragmented incumbent solutions"
            },
            {
                "type": "bullets",
                "title": "Market Problem We're Solving",
                "body": "Enterprise teams lose 40% of productivity to manual, disconnected workflows.",
                "bullets": [
                    "87% of Fortune 500 still rely on legacy point solutions with no unified data layer",
                    "Average enterprise uses 130+ SaaS tools, creating critical integration debt",
                    "Manual workflow management costs enterprises $2.9T annually in lost productivity",
                    "Existing automation tools require 6-12 months implementation cycles",
                    "No incumbent solution addresses AI-native workflow orchestration at scale"
                ]
            },
            {
                "type": "two_column",
                "title": "Our Competitive Moat vs. Incumbents",
                "left_column": {
                    "header": "✅ Our Advantages",
                    "bullets": [
                        "AI-native from day one — no legacy architecture debt",
                        "Sub-30-day time-to-value vs. 6+ months for competitors",
                        "Proprietary workflow graph ML model trained on 50M+ events",
                        "Open API ecosystem with 300+ native integrations",
                        "SOC 2 Type II + GDPR + HIPAA compliant out of the box"
                    ]
                },
                "right_column": {
                    "header": "❌ Competitor Weaknesses",
                    "bullets": [
                        "Workato/Zapier: No enterprise-grade AI layer or compliance",
                        "ServiceNow: Complex, expensive, 12+ month deployments",
                        "MS Power Automate: Microsoft ecosystem lock-in",
                        "Boomi: Legacy architecture limiting AI integration",
                        "Custom builds: 3-5x higher TCO, no scalability"
                    ]
                }
            },
            {
                "type": "section_divider",
                "section_num": 2,
                "title": "Financial Performance",
                "subtitle": "Accelerating growth with improving unit economics"
            },
            {
                "type": "chart",
                "title": "ARR Growth — Consistent Acceleration",
                "chart_config": arr_chart,
                "insight": f"ARR grew {kpis['avg_growth_pct']}% YoY, accelerating from 24% in prior year"
            },
            {
                "type": "chart",
                "title": "Regional Revenue Expansion",
                "chart_config": revenue_chart,
                "insight": "APAC fastest-growing at +48% QoQ; EMEA expansion beginning Q3 2024"
            },
            {
                "type": "chart",
                "title": "Customer Acquisition & Retention",
                "chart_config": customer_chart,
                "insight": f"Churn consistently below 2%; NRR of {kpis['nrr']}% demonstrates strong expansion"
            },
            {
                "type": "chart",
                "title": "Product Revenue Mix",
                "chart_config": product_chart,
                "insight": "Enterprise Suite now 58% of revenue, up from 41% — favorable mix shift"
            },
            {
                "type": "section_divider",
                "section_num": 3,
                "title": "Use of Funds",
                "subtitle": "Strategic allocation to drive path to $200M ARR"
            },
            {
                "type": "kpi",
                "title": "$50M Series B — Capital Deployment",
                "stats": [
                    {"value": "45%", "label": "Go-to-Market & Sales"},
                    {"value": "30%", "label": "Product & Engineering"},
                    {"value": "15%", "label": "International Expansion"},
                    {"value": "10%", "label": "G&A & Operations"},
                ],
                "notes": "Target: $200M ARR by Q4 2026 with 75%+ gross margins"
            },
            {
                "type": "bullets",
                "title": "18-Month Execution Roadmap",
                "body": "Clear milestones from $75M → $200M ARR with capital efficiency.",
                "bullets": [
                    "Q1 2025: Launch enterprise self-serve tier; expand SMB motion to 500+ accounts",
                    "Q2 2025: Open London & Singapore offices; hire 40 GTM headcount in EMEA/APAC",
                    "Q3 2025: GA release of Acme AI Studio — agentic workflow builder",
                    "Q4 2025: Reach $120M ARR milestone; initiate strategic channel partnerships",
                    "H1 2026: Close Series C at $300M+ ARR run-rate; IPO readiness assessment"
                ]
            },
            {
                "type": "two_column",
                "title": "The Team & Track Record",
                "left_column": {
                    "header": "🏆 Leadership",
                    "bullets": [
                        "CEO: 2x founder, ex-Salesforce VP Product (scaled $0→$800M)",
                        "CTO: Ex-Google Brain, 12 patents in ML workflow optimization",
                        "CRO: Built and scaled Snowflake's enterprise GTM to $500M ARR",
                        "CFO: Ex-Goldman Sachs, led 3 successful SaaS IPOs",
                        "Advisors: Jensen Huang, Patrick Collison, Marc Benioff"
                    ]
                },
                "right_column": {
                    "header": "📊 Investor Validation",
                    "bullets": [
                        "Backed by Sequoia, Andreessen Horowitz, General Catalyst",
                        "$120M raised across Seed, Series A — all milestone-based",
                        "97 NPS score across enterprise customer base",
                        "Gartner Cool Vendor 2024 — Workflow Intelligence category",
                        "Forbes AI 50 and Inc. 5000 recognitions"
                    ]
                }
            },
            {
                "type": "closing",
                "title": "Let's Build the Future Together",
                "contact": "investors@acme.io  |  www.acme.io/investors  |  +1 (415) 555-0100"
            }
        ]
    }
    return deck_json


def build_sample_executive_review():
    kpis = get_kpi_summary()
    cost_data = get_dataset("cost_breakdown")
    revenue_data = get_dataset("revenue_by_region")

    cost_chart = {
        "type": "stacked_column",
        "title": "Operating Cost Structure by Quarter",
        "categories": [d["period"] for d in cost_data[-4:]],
        "series": [
            {"name": "R&D", "values": [d.get("R&D", 0) for d in cost_data[-4:]]},
            {"name": "Sales & Mktg", "values": [d.get("Sales & Marketing", 0) for d in cost_data[-4:]]},
            {"name": "COGS", "values": [d.get("COGS", 0) for d in cost_data[-4:]]},
            {"name": "G&A", "values": [d.get("G&A", 0) for d in cost_data[-4:]]},
        ]
    }

    deck_json = {
        "title": "Q4 2024 Executive Business Review",
        "slides": [
            {
                "type": "cover",
                "title": "Q4 2024 Executive Business Review",
                "subtitle": "Performance Summary & 2025 Strategic Priorities",
                "meta": "Board of Directors · February 2025",
                "right_content": "Strong Q4 caps exceptional year with ARR growth accelerating to 32% YoY and NRR reaching all-time high of 118%."
            },
            {
                "type": "kpi",
                "title": "Q4 2024 Performance Scorecard",
                "stats": [
                    {"value": kpis["arr_formatted"], "label": "ARR (Q4 Close)"},
                    {"value": f"{kpis['avg_growth_pct']}%", "label": "YoY Growth"},
                    {"value": f"{kpis['gross_margin']}%", "label": "Gross Margin"},
                    {"value": f"{kpis['nrr']}%", "label": "Net Revenue Retention"},
                ],
                "notes": "All metrics vs. Q4 2023 baseline. Beat plan on all 4 KPIs."
            },
            {
                "type": "bullets",
                "title": "Q4 Highlights — Exceptional Execution",
                "body": "Q4 2024 was our strongest quarter ever across revenue, retention, and product.",
                "bullets": [
                    f"ARR of {kpis['arr_formatted']} exceeded plan by 8% — driven by APAC and enterprise expansion",
                    "Closed 12 new enterprise accounts >$500K ACV including 2 Fortune 100 logos",
                    "Launched Acme AI Studio beta — 94% satisfaction in pilot with 35 enterprise customers",
                    f"NRR reached {kpis['nrr']}% — highest in company history, reflecting deep product adoption",
                    "Operating expenses grew 18% vs. revenue growth of 32% — improving leverage"
                ]
            },
            {
                "type": "chart",
                "title": "Cost Structure & Operating Leverage",
                "chart_config": cost_chart,
                "insight": f"Opex/Revenue ratio improved from 78% to 64% — 14-point efficiency gain"
            },
            {
                "type": "two_column",
                "title": "2025 Strategic Priorities",
                "left_column": {
                    "header": "🎯 Growth Imperatives",
                    "bullets": [
                        "Scale enterprise motion to 150+ ACV >$1M accounts",
                        "Launch EMEA operations with London HQ by Q2",
                        "Release AI Studio GA — target $15M incremental ARR",
                        "Expand channel partner ecosystem to 50+ GSIs"
                    ]
                },
                "right_column": {
                    "header": "⚠️ Risk Mitigations",
                    "bullets": [
                        "Macro: diversify beyond tech vertical to FSI & Healthcare",
                        "Competition: accelerate AI differentiation roadmap",
                        "Talent: expand eng capacity in low-cost hubs (Warsaw, Bangalore)",
                        "GTM: improve mid-market sales velocity and self-serve"
                    ]
                }
            },
            {
                "type": "bullets",
                "title": "Board Action Items & Approvals Needed",
                "bullets": [
                    "Approve $50M Series B term sheet — target close by March 31, 2025",
                    "Ratify 2025 operating plan: $120M ARR target with 68% gross margin",
                    "Approve expansion of ESOP pool by 3% ahead of Series B close",
                    "Review and endorse international expansion business case for EU/APAC",
                    "Audit committee: schedule SOX readiness assessment for H2 2025"
                ]
            },
            {
                "type": "closing",
                "title": "Questions & Discussion",
                "contact": "CEO: sarah.chen@acme.io  |  CFO: mark.rivera@acme.io  |  Board materials: board.acme.io"
            }
        ]
    }
    return deck_json


if __name__ == "__main__":
    print("🏗️  Building sample PPTX decks...\n")
    
    themes_to_build = [
        ("Investor Pitch", build_sample_investor_deck, "investor_deck"),
        ("Executive Dark", build_sample_executive_review, "executive_review"),
        ("Corporate Clean", build_sample_investor_deck, "corporate_investor"),
    ]
    
    output_files = []
    
    for theme_name, builder_fn, filename in themes_to_build:
        print(f"  📊 Building '{filename}' with theme '{theme_name}'...")
        deck_json = builder_fn()
        output_path = f"/mnt/user-data/outputs/{filename}_{theme_name.replace(' ', '_').lower()}.pptx"
        
        built = build_deck(deck_json, theme_name=theme_name, output_path=output_path)
        print(f"  ✅ Built: {built}")
        output_files.append(built)
    
    print(f"\n✨ Done! Generated {len(output_files)} presentation decks.")
    print("Files:")
    for f in output_files:
        import os
        size_kb = os.path.getsize(f) // 1024
        print(f"  • {f} ({size_kb} KB)")
