"""Brief analysis: turns free-text requirements into a domain-aware context.

This is deliberately deterministic. Domain heuristics choose vocabulary and
seed templates, then every artifact is generated from that shared context so
the proposals, UX spec, workflow and demo stay consistent with each other.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


def _title(value: str) -> str:
    return " ".join(word.capitalize() if word.islower() else word for word in value.split())


def _snake(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value).strip("_").lower()
    return cleaned


def _plural(value: str) -> str:
    head, _, last = value.rpartition(" ")
    if last.endswith("y") and not last.endswith(("ay", "ey", "oy", "uy")):
        last = last[:-1] + "ies"
    elif last.endswith(("s", "x", "z", "ch", "sh")):
        last = last + "es"
    else:
        last = last + "s"
    return f"{head} {last}".strip()


@dataclass(frozen=True)
class DomainRule:
    domain: str
    keywords: tuple[str, ...]
    primary: str
    secondary: str
    customer: str
    roles: tuple[str, ...]
    kpis: tuple[str, ...]
    flows: tuple[str, ...]
    statuses: tuple[str, ...]
    record_titles: tuple[str, ...]
    people: tuple[str, ...]
    companies: tuple[str, ...]

    def matches(self, text: str) -> int:
        return sum(1 for keyword in self.keywords if keyword in text)


RULES: tuple[DomainRule, ...] = (
    DomainRule(
        domain="field service operations",
        keywords=("hvac", "technician", "field service", "dispatch", "work order", "plumbing", "electrical", "maintenance", "contractor"),
        primary="Work Order",
        secondary="Technician",
        customer="Customer",
        roles=("Dispatcher", "Technician", "Operations Manager"),
        kpis=("First-time fix rate", "Average response time", "Technician utilization", "Revenue per completed job"),
        flows=("Intake & triage", "Dispatch & scheduling", "On-site execution", "Closeout & invoicing"),
        statuses=("New", "Scheduled", "On site", "Blocked", "Complete"),
        record_titles=("No cooling – rooftop unit", "Quarterly maintenance", "Thermostat offline", "Leak inspection", "Compressor failure", "Filter replacement"),
        people=("Maya Chen", "Diego Alvarez", "Priya Nair", "Tom Becker", "Aisha Robinson", "Noah Williams"),
        companies=("Northwind Mechanical", "Bluebird Facilities", "Cedar Grove HOA", "Summit Retail Group", "Harbor Dental", "Ridgeway Property"),
    ),
    DomainRule(
        domain="patient care coordination",
        keywords=("patient", "clinic", "health", "medical", "appointment", "ehr", "hipaa", "hospital", "care"),
        primary="Appointment",
        secondary="Clinician",
        customer="Patient",
        roles=("Front Desk", "Clinician", "Practice Manager"),
        kpis=("Average wait time", "No-show rate", "Clinician utilization", "Patient satisfaction"),
        flows=("Booking & intake", "Triage", "Visit documentation", "Follow-up & billing"),
        statuses=("Requested", "Scheduled", "Checked in", "In visit", "Complete"),
        record_titles=("Annual physical", "Follow-up consultation", "New patient intake", "Lab review", "Telehealth check-in", "Pre-op clearance"),
        people=("Dr. Elena Rao", "Dr. Marcus Hill", "Nurse Bea Okafor", "Dr. Sam Levine", "Nina Torres"),
        companies=("Cedar Grove Clinic", "Harbor Family Health", "Summit Pediatrics", "Northwind Cardiology", "Bluebird Wellness"),
    ),
    DomainRule(
        domain="finance operations",
        keywords=("invoice", "payment", "accounting", "finance", "ledger", "expense", "billing", "payroll"),
        primary="Invoice",
        secondary="Accountant",
        customer="Client",
        roles=("Analyst", "Approver", "Controller"),
        kpis=("Days sales outstanding", "Approval cycle time", "Exception rate", "Monthly close time"),
        flows=("Invoice intake", "Coding & approval", "Payment execution", "Reconciliation"),
        statuses=("Received", "In review", "Approved", "On hold", "Paid"),
        record_titles=("Vendor invoice – March", "Expense reimbursement", "Retainer invoice", "Credit note", "Subscription renewal", "Travel expense batch"),
        people=("Ravi Kapoor", "Jenny Park", "Omar Haddad", "Lena Fischer", "Chris Doyle"),
        companies=("Northwind Supply Co.", "Bluebird Media", "Cedar Grove Realty", "Summit Logistics", "Harbor Digital"),
    ),
    DomainRule(
        domain="customer support",
        keywords=("ticket", "support", "helpdesk", "customer service", "sla", "chatbot", "knowledge base"),
        primary="Ticket",
        secondary="Support Agent",
        customer="Customer",
        roles=("Agent", "Team Lead", "Admin"),
        kpis=("First response time", "Resolution time", "CSAT", "Reopen rate"),
        flows=("Ticket intake", "Triage & routing", "Resolution", "Follow-up"),
        statuses=("New", "Triaged", "Assigned", "Waiting", "Resolved"),
        record_titles=("Login issue reported", "Billing discrepancy", "API timeout errors", "Feature request", "Data export failure", "Password reset loop"),
        people=("Maya Chen", "Leo Martins", "Priya Nair", "Sam Osei", "Tara Singh"),
        companies=("Northwind Retail", "Bluebird SaaS", "Cedar Grove Media", "Summit Bank", "Harbor Labs"),
    ),
    DomainRule(
        domain="inventory & procurement",
        keywords=("inventory", "warehouse", "stock", "procurement", "supplier", "purchase order", "fulfillment"),
        primary="Purchase Order",
        secondary="Warehouse Operator",
        customer="Supplier",
        roles=("Buyer", "Warehouse Lead", "Finance Approver"),
        kpis=("Stockout rate", "Carrying cost", "PO cycle time", "Fill rate"),
        flows=("Demand signal", "Purchase approval", "Receiving", "Reconciliation"),
        statuses=("Draft", "Approved", "Ordered", "Received", "Closed"),
        record_titles=("Reorder – safety stock", "Bulk packaging order", "Expedited parts order", "Quarterly consumables", "Supplier backorder", "Spare parts restock"),
        people=("Ana Silva", "Kofi Mensah", "Ivy Zhang", "Ben Carter", "Rosa Diaz"),
        companies=("Northwind Components", "Bluebird Plastics", "Cedar Grove Metals", "Summit Electronics", "Harbor Packaging"),
    ),
    DomainRule(
        domain="sales pipeline",
        keywords=("sales", "crm", "lead", "pipeline", "opportunity", "deal", "account executive"),
        primary="Opportunity",
        secondary="Sales Rep",
        customer="Account",
        roles=("SDR", "Account Executive", "Sales Manager"),
        kpis=("Pipeline coverage", "Win rate", "Sales cycle length", "Forecast accuracy"),
        flows=("Lead capture", "Qualification", "Proposal", "Close & handoff"),
        statuses=("New", "Qualifying", "Proposal", "Negotiation", "Won"),
        record_titles=("Enterprise renewal", "Expansion – new region", "Pilot conversion", "Competitive displacement", "Upsell – analytics", "Inbound demo follow-up"),
        people=("Maya Chen", "Diego Alvarez", "Priya Nair", "Tom Becker", "Aisha Robinson"),
        companies=("Northwind Group", "Bluebird Health", "Cedar Grove Bank", "Summit Robotics", "Harbor Media"),
    ),
    DomainRule(
        domain="education operations",
        keywords=("student", "course", "school", "learning", "instructor", "enrollment", "curriculum"),
        primary="Enrollment",
        secondary="Instructor",
        customer="Student",
        roles=("Advisor", "Instructor", "Registrar"),
        kpis=("Enrollment completion", "Time to advise", "Course fill rate", "Student satisfaction"),
        flows=("Inquiry", "Advising", "Enrollment", "Progress tracking"),
        statuses=("Inquiry", "Advising", "Enrolled", "Waitlisted", "Complete"),
        record_titles=("Fall term enrollment", "Prerequisite review", "Transfer credit request", "Course waitlist", "Advisor follow-up", "Scholarship application"),
        people=("Dr. Elena Rao", "Marcus Hill", "Bea Okafor", "Sam Levine", "Nina Torres"),
        companies=("Cedar Grove University", "Harbor Community College", "Summit Institute", "Northwind Academy", "Bluebird Online"),
    ),
    DomainRule(
        domain="property management",
        keywords=("property", "tenant", "lease", "real estate", "building", "landlord", "rental"),
        primary="Maintenance Request",
        secondary="Property Manager",
        customer="Tenant",
        roles=("Tenant", "Property Manager", "Vendor"),
        kpis=("Response time", "Vacancy rate", "Cost per request", "Tenant satisfaction"),
        flows=("Request intake", "Triage", "Vendor dispatch", "Closeout"),
        statuses=("New", "Triaged", "Vendor assigned", "In progress", "Closed"),
        record_titles=("Heating failure – unit 4B", "Leak under kitchen sink", "Common area lighting", "Lock replacement", "Elevator inspection", "Parking permit"),
        people=("Maya Chen", "Diego Alvarez", "Priya Nair", "Tom Becker", "Aisha Robinson"),
        companies=("Cedar Grove Apartments", "Harbor Lofts", "Summit Tower", "Bluebird Commons", "Northwind Plaza"),
    ),
    DomainRule(
        domain="logistics & delivery",
        keywords=("shipping", "freight", "delivery", "logistics", "carrier", "shipment", "warehouse"),
        primary="Shipment",
        secondary="Dispatcher",
        customer="Shipper",
        roles=("Dispatcher", "Carrier Manager", "Finance"),
        kpis=("On-time delivery", "Cost per shipment", "Exception rate", "Carrier scorecard"),
        flows=("Booking", "Dispatch", "Tracking", "Settlement"),
        statuses=("Booked", "Dispatched", "In transit", "Exception", "Delivered"),
        record_titles=("Priority freight – west", "Cold chain delivery", "Carrier pickup delay", "Return shipment", "International consolidation", "Same-day courier"),
        people=("Maya Chen", "Diego Alvarez", "Priya Nair", "Tom Becker", "Aisha Robinson"),
        companies=("Northwind Foods", "Bluebird Pharma", "Cedar Grove Retail", "Summit Manufacturing", "Harbor Imports"),
    ),
)

DEFAULT_RULE = DomainRule(
    domain="business operations",
    keywords=(),
    primary="Request",
    secondary="Team Member",
    customer="Customer",
    roles=("Requester", "Operations Specialist", "Manager"),
    kpis=("Cycle time", "Throughput", "SLA compliance", "Satisfaction"),
    flows=("Intake", "Triage", "Fulfillment", "Closure"),
    statuses=("New", "Triaged", "In progress", "Blocked", "Done"),
    record_titles=("New service request", "Process exception", "Follow-up item", "Data correction", "Approval needed", "Onboarding task"),
    people=("Maya Chen", "Diego Alvarez", "Priya Nair", "Tom Becker", "Aisha Robinson"),
    companies=("Northwind Co.", "Bluebird Inc.", "Cedar Grove Ltd.", "Summit Group", "Harbor Partners"),
)

DEFAULT_TECH = ("Python", "FastAPI", "React", "PostgreSQL")


@dataclass
class ProductContext:
    project_name: str
    requirements: str
    tools: list[str]
    tech: list[str]
    apis: list[str]
    data_sources: list[str]
    domain: str
    primary: str
    primary_plural: str
    primary_table: str
    secondary: str
    secondary_plural: str
    secondary_table: str
    customer: str
    customer_plural: str
    customer_table: str
    roles: list[str]
    kpis: list[str]
    flows: list[str]
    statuses: list[str]
    record_titles: list[str]
    people: list[str]
    companies: list[str]
    tech_stack: str
    tools_stack: str
    api_stack: str
    integration_candidates: list[str]
    req_excerpt: str
    records: list[dict[str, Any]] = field(default_factory=list)

    @property
    def product_label(self) -> str:
        return self.project_name

    @property
    def slug(self) -> str:
        return _snake(self.project_name) or "product"

    def brief_dict(self) -> dict[str, Any]:
        return {
            "name": self.project_name,
            "business_requirements": self.requirements,
            "tools_inventory": self.tools,
            "target_technology": self.tech,
            "required_apis": self.apis,
            "data_sources": self.data_sources,
        }


def _make_records(rule: DomainRule, ctx_fields: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for index in range(8):
        status = rule.statuses[index % len(rule.statuses)]
        priority = ("Urgent", "High", "Medium", "Low")[index % 4]
        records.append(
            {
                "id": f"{rule.primary[:2].upper()}-{1042 + index * 7}",
                "title": rule.record_titles[index % len(rule.record_titles)],
                "customer": rule.companies[index % len(rule.companies)],
                "assignee": rule.people[index % len(rule.people)],
                "status": status,
                "priority": priority,
                "due": f"2026-12-{8 + index:02d}",
                "value": 850 + index * 425,
                "description": (
                    f"{rule.customer} reported an issue requiring follow-up. "
                    f"The {rule.primary.lower()} was captured through the intake channel, "
                    f"triaged by the {rule.roles[0].lower()}, and assigned to {rule.people[index % len(rule.people)]}."
                ),
            }
        )
    return records


def analyze_brief(
    project_name: str,
    requirements: str,
    tools: list[str],
    tech: list[str],
    apis: list[str],
    data_sources: list[str],
) -> ProductContext:
    haystack = " ".join([project_name, requirements, *tools, *tech, *apis]).lower()
    best = DEFAULT_RULE
    best_score = 0
    for rule in RULES:
        score = rule.matches(haystack)
        if score > best_score:
            best, best_score = rule, score
    if best_score == 0:
        best = DEFAULT_RULE

    cleaned_tech = tech or list(DEFAULT_TECH)
    integrations: list[str] = []
    seen: set[str] = set()

    def _system_key(value: str) -> str:
        # "Salesforce REST API", "Salesforce" and "salesforce" are one system.
        words = re.findall(r"[a-z0-9]+", value.lower())
        return words[0] if words else value.lower()

    for item in [*apis, *tools]:
        key = _system_key(item)
        if key in seen:
            continue
        if any(_system_key(existing) == key for existing in cleaned_tech):
            continue
        seen.add(key)
        integrations.append(item)

    excerpt = " ".join(requirements.split())
    if len(excerpt) > 320:
        excerpt = excerpt[:317].rstrip() + "…"

    context = ProductContext(
        project_name=project_name,
        requirements=requirements,
        tools=tools,
        tech=cleaned_tech,
        apis=apis,
        data_sources=data_sources,
        domain=best.domain,
        primary=best.primary,
        primary_plural=_plural(best.primary),
        primary_table=_snake(_plural(best.primary)),
        secondary=best.secondary,
        secondary_plural=_plural(best.secondary),
        secondary_table=_snake(_plural(best.secondary)),
        customer=best.customer,
        customer_plural=_plural(best.customer),
        customer_table=_snake(_plural(best.customer)),
        roles=list(best.roles),
        kpis=list(best.kpis),
        flows=list(best.flows),
        statuses=list(best.statuses),
        record_titles=list(best.record_titles),
        people=list(best.people),
        companies=list(best.companies),
        tech_stack=", ".join(cleaned_tech),
        tools_stack=", ".join(tools) if tools else "No existing tooling declared",
        api_stack=", ".join(apis) if apis else "No external APIs declared",
        integration_candidates=integrations,
        req_excerpt=excerpt,
    )
    context.records = _make_records(best, {})
    return context
