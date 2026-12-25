from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.activities.models import Activity
from apps.customers.models import Company, Person, PersonCompanyRelation
from apps.leads.models import Lead
from apps.organizations.models import Organization, OrganizationMembership
from apps.sales.models import Deal
from apps.tasks.models import Task

User = get_user_model()

DEMO_ORGS = (
    ("Zeno Tech Solutions", "zeno-demo"),
    ("Pars Trading Group", "pars-trading"),
)

DEMO_USERS = (
    {
        "email": "superadmin@zenocrm.local",
        "first_name": "Sara",
        "last_name": "Hosseini",
        "is_staff": True,
        "is_superuser": True,
        "memberships": {
            "zeno-demo": OrganizationMembership.Role.OWNER,
            "pars-trading": OrganizationMembership.Role.OWNER,
        },
    },
    {
        "email": "owner@zenocrm.local",
        "first_name": "Amir",
        "last_name": "Rahimi",
        "is_staff": False,
        "is_superuser": False,
        "memberships": {
            "zeno-demo": OrganizationMembership.Role.OWNER,
            "pars-trading": OrganizationMembership.Role.MEMBER,
        },
    },
    {
        "email": "admin@zenocrm.local",
        "first_name": "Neda",
        "last_name": "Karimi",
        "is_staff": False,
        "is_superuser": False,
        "memberships": {
            "zeno-demo": OrganizationMembership.Role.ADMIN,
        },
    },
    {
        "email": "manager@zenocrm.local",
        "first_name": "Reza",
        "last_name": "Moradi",
        "is_staff": False,
        "is_superuser": False,
        "memberships": {
            "zeno-demo": OrganizationMembership.Role.MANAGER,
            "pars-trading": OrganizationMembership.Role.OWNER,
        },
    },
    {
        "email": "member@zenocrm.local",
        "first_name": "Mina",
        "last_name": "Ahmadi",
        "is_staff": False,
        "is_superuser": False,
        "memberships": {
            "zeno-demo": OrganizationMembership.Role.MEMBER,
        },
    },
)


class Command(BaseCommand):
    help = "Seed realistic demo organizations, users (all roles), and CRM records. Safe to run repeatedly."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="ZenoDemo@123",
            help="Password assigned to all seeded demo users (default: ZenoDemo@123).",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing demo organizations (zeno-demo, pars-trading) before re-seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        password = options["password"]
        reset = options["reset"]

        if not settings.DEBUG:
            self.stdout.write(
                self.style.WARNING(
                    "Running seed_demo with DEBUG=False. Remember to remove or rotate demo accounts before real use."
                )
            )

        if reset:
            slugs = [slug for _, slug in DEMO_ORGS]
            deleted_count, _ = Organization.objects.filter(slug__in=slugs).delete()
            self.stdout.write(self.style.WARNING(f"Reset demo organizations (objects removed: {deleted_count})."))

        orgs = {}
        for name, slug in DEMO_ORGS:
            org, _ = Organization.objects.get_or_create(
                slug=slug,
                defaults={"name": name, "is_active": True},
            )
            if org.name != name or not org.is_active:
                org.name = name
                org.is_active = True
                org.save(update_fields=["name", "is_active", "updated_at"])
            orgs[slug] = org

        users = {}
        for spec in DEMO_USERS:
            user, _created = User.objects.get_or_create(
                email=spec["email"],
                defaults={
                    "first_name": spec["first_name"],
                    "last_name": spec["last_name"],
                    "is_active": True,
                    "is_staff": spec["is_staff"],
                    "is_superuser": spec["is_superuser"],
                },
            )
            user.first_name = spec["first_name"]
            user.last_name = spec["last_name"]
            user.is_active = True
            user.is_staff = spec["is_staff"]
            user.is_superuser = spec["is_superuser"]
            user.set_password(password)
            user.save()
            users[spec["email"]] = user

            for org_slug, role in spec["memberships"].items():
                OrganizationMembership.objects.update_or_create(
                    user=user,
                    organization=orgs[org_slug],
                    defaults={"role": role, "is_active": True},
                )

        self._seed_zeno_demo(orgs["zeno-demo"], users)
        self._seed_pars_trading(orgs["pars-trading"], users)

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
        self.stdout.write("")
        self.stdout.write("Seeded accounts (all share the same password):")
        self.stdout.write("-" * 76)
        self.stdout.write(f"{'Email':<30} {'Role(s)':<34} {'Password'}")
        self.stdout.write("-" * 76)
        for spec in DEMO_USERS:
            roles_desc = ", ".join(f"{slug}:{role}" for slug, role in spec["memberships"].items())
            if spec["is_superuser"]:
                roles_desc += " [superuser]"
            self.stdout.write(f"{spec['email']:<30} {roles_desc:<34} {password}")
        self.stdout.write("-" * 76)

    def _seed_zeno_demo(self, org, users):
        owner = users["owner@zenocrm.local"]
        admin = users["admin@zenocrm.local"]
        manager = users["manager@zenocrm.local"]
        member = users["member@zenocrm.local"]

        today = timezone.localdate()
        now = timezone.now()

        company_specs = [
            ("Aria Cloud Systems", "Cloud Infrastructure", "Tehran", "https://ariacloud.example", "+98 21 8800 1101", "hello@ariacloud.example", owner, "Enterprise hosting and DevOps customer."),
            ("Kian Logistics", "Supply Chain", "Isfahan", "https://kianlogistics.example", "+98 31 3220 4402", "sales@kianlogistics.example", manager, "Regional fleet tracking expansion planned."),
            ("Saman Health Labs", "Healthcare", "Shiraz", "https://samanlabs.example", "+98 71 3620 5503", "info@samanlabs.example", admin, "Diagnostic lab network evaluating CRM rollout."),
            ("Behzad Retail Group", "E-Commerce", "Mashhad", "https://behzadretail.example", "+98 51 3840 7704", "contact@behzadretail.example", member, "Multi-branch retailer seeking unified customer view."),
            ("Nava Energy Tech", "Energy", "Tabriz", "https://navaenergy.example", "+98 41 3330 8805", "ops@navaenergy.example", manager, "Industrial automation and solar monitoring."),
        ]
        companies = {}
        for name, industry, city, website, phone, email, assigned_to, notes in company_specs:
            comp, _ = Company.objects.get_or_create(
                organization=org,
                name=name,
                defaults={
                    "legal_name": f"{name} Co.",
                    "industry": industry,
                    "city": city,
                    "website": website,
                    "phone": phone,
                    "email": email,
                    "assigned_to": assigned_to,
                    "notes": notes,
                },
            )
            companies[name] = comp

        person_specs = [
            ("Ali", "Ebrahimi", "ali.ebrahimi@ariacloud.example", "+98 912 100 2001", "CTO", "Aria Cloud Systems", owner),
            ("Maryam", "Soltani", "maryam.soltani@ariacloud.example", "+98 912 100 2002", "VP Sales", "Aria Cloud Systems", manager),
            ("Hamid", "Ghorbani", "hamid.ghorbani@kianlogistics.example", "+98 913 100 2003", "Operations Director", "Kian Logistics", manager),
            ("Leila", "Shirazi", "leila.shirazi@samanlabs.example", "+98 917 100 2004", "Managing Director", "Saman Health Labs", admin),
            ("Omid", "Rostami", "omid.rostami@behzadretail.example", "+98 915 100 2005", "Head of Marketing", "Behzad Retail Group", member),
            ("Fatemeh", "Nazari", "fatemeh.nazari@navaenergy.example", "+98 914 100 2006", "Procurement Lead", "Nava Energy Tech", manager),
            ("Sina", "Tehrani", "sina.tehrani@kianlogistics.example", "+98 912 100 2007", "IT Manager", "Kian Logistics", member),
            ("Zahra", "Kazemi", "zahra.kazemi@independent.example", "+98 912 100 2008", "Business Consultant", None, owner),
        ]
        people = {}
        for first, last, email, phone, title, comp_name, assigned_to in person_specs:
            person, _ = Person.objects.get_or_create(
                organization=org,
                email=email,
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "phone": phone,
                    "job_title": title,
                    "assigned_to": assigned_to,
                    "notes": f"Primary contact ({title}).",
                },
            )
            people[email] = person
            if comp_name:
                PersonCompanyRelation.objects.get_or_create(
                    organization=org,
                    person=person,
                    company=companies[comp_name],
                    defaults={"role_title": title, "is_primary": True},
                )

        lead_specs = [
            ("Inbound website demo — Aria Cloud", "Ali", "Ebrahimi", "ali.ebrahimi@ariacloud.example", "+98 912 100 2001", "Aria Cloud Systems", "CTO", Lead.Source.WEBSITE, Lead.Status.CONVERTED, owner, "Converted after technical discovery."),
            ("Fleet CRM API inquiry", "Pouya", "Danesh", "pouya.danesh@fastfreight.example", "+98 912 300 4001", "FastFreight", "Product Lead", Lead.Source.API, Lead.Status.NEW, member, "Submitted from landing page webhook."),
            ("Clinic branch automation", "Shirin", "Farhadi", "shirin.farhadi@medcare.example", "+98 912 300 4002", "MedCare Clinics", "Operations Lead", Lead.Source.REFERRAL, Lead.Status.QUALIFIED, manager, "Ready for conversion and proposal."),
            ("Retail loyalty integration", "Kaveh", "Amini", "kaveh.amini@digistore.example", "+98 912 300 4003", "DigiStore", "CEO", Lead.Source.WEBSITE, Lead.Status.CONTACTED, member, "Initial intro call completed."),
            ("Solar partner referral", "Farid", "Mousavi", "farid.mousavi@sungrid.example", "+98 912 300 4004", "SunGrid", "Sales Head", Lead.Source.REFERRAL, Lead.Status.QUALIFIED, admin, "High-value B2B opportunity."),
            ("Manual trade show contact", "Parisa", "Salehi", "parisa.salehi@atlasbox.example", "+98 912 300 4005", "AtlasBox", "Coordinator", Lead.Source.MANUAL, Lead.Status.NEW, member, "Collected at Tehran Expo."),
            ("Out-of-scope small inquiry", "Mehdi", "Jafari", "mehdi.jafari@solo.example", "+98 912 300 4006", "Solo Studio", "Freelancer", Lead.Source.OTHER, Lead.Status.DISQUALIFIED, member, "Budget below minimum tier."),
            ("Annual analytics license", "Negar", "Hakimi", "negar.hakimi@datavision.example", "+98 912 300 4007", "DataVision", "BI Manager", Lead.Source.API, Lead.Status.CONTACTED, manager, "Requested pricing sheet."),
        ]
        leads = {}
        for title, first, last, email, phone, comp_name, job_title, source, status, assigned_to, notes in lead_specs:
            defaults = {
                "first_name": first,
                "last_name": last,
                "email": email,
                "phone": phone,
                "company_name": comp_name,
                "job_title": job_title,
                "source": source,
                "status": status,
                "assigned_to": assigned_to,
                "notes": notes,
            }
            if status == Lead.Status.CONVERTED:
                defaults.update(
                    {
                        "person": people["ali.ebrahimi@ariacloud.example"],
                        "company": companies["Aria Cloud Systems"],
                        "converted_person": people["ali.ebrahimi@ariacloud.example"],
                        "converted_company": companies["Aria Cloud Systems"],
                        "converted_at": now - timedelta(days=12),
                        "converted_by": owner,
                    }
                )
            lead, _ = Lead.objects.get_or_create(
                organization=org,
                title=title,
                defaults=defaults,
            )
            leads[title] = lead

        deal_specs = [
            ("Aria Cloud Annual Platform", Decimal("18500.00"), Deal.Stage.NEGOTIATION, today + timedelta(days=10), "ali.ebrahimi@ariacloud.example", "Aria Cloud Systems", owner, "", "Security review pending legal sign-off."),
            ("Kian Logistics Regional Rollout", Decimal("12400.00"), Deal.Stage.PROPOSAL, today + timedelta(days=20), "hamid.ghorbani@kianlogistics.example", "Kian Logistics", manager, "", "Proposal sent covering 45 seats."),
            ("Saman Labs Enterprise Suite", Decimal("24000.00"), Deal.Stage.WON, today - timedelta(days=5), "leila.shirazi@samanlabs.example", "Saman Health Labs", admin, "", "Signed 12-month contract."),
            ("Behzad Retail Omnichannel CRM", Decimal("9600.00"), Deal.Stage.QUALIFICATION, today + timedelta(days=30), "omid.rostami@behzadretail.example", "Behzad Retail Group", member, "", "Discovery workshop scheduled."),
            ("Nava Energy Field Service", Decimal("15200.00"), Deal.Stage.PROPOSAL, today + timedelta(days=18), "fatemeh.nazari@navaenergy.example", "Nava Energy Tech", manager, "", "Awaiting technical approval."),
            ("Aria Cloud Support Add-on", Decimal("4800.00"), Deal.Stage.WON, today - timedelta(days=2), "maryam.soltani@ariacloud.example", "Aria Cloud Systems", owner, "", "24/7 SLA upgrade closed."),
            ("Kian Legacy Migration", Decimal("7500.00"), Deal.Stage.LOST, today - timedelta(days=9), "sina.tehrani@kianlogistics.example", "Kian Logistics", member, "Timeline postponed to next fiscal year", "Re-engage in Q3."),
            ("Advisory Retainer Package", Decimal("6200.00"), Deal.Stage.QUALIFICATION, today + timedelta(days=25), "zahra.kazemi@independent.example", None, owner, "", "Initial scope discussion."),
        ]
        deals = {}
        for title, amount, stage, close_date, person_email, comp_name, deal_owner, lost_reason, notes in deal_specs:
            defaults = {
                "amount": amount,
                "stage": stage,
                "expected_close_date": close_date,
                "person": people[person_email] if person_email else None,
                "company": companies[comp_name] if comp_name else None,
                "owner": deal_owner,
                "lost_reason": lost_reason,
                "notes": notes,
            }
            if stage in Deal.CLOSED_STAGES:
                defaults["closed_at"] = now - timedelta(days=2)
                defaults["closed_by"] = deal_owner
            deal, _ = Deal.objects.get_or_create(
                organization=org,
                title=title,
                defaults=defaults,
            )
            deals[title] = deal

        task_specs = [
            ("Send revised contract to Aria Cloud", "Include SLA appendix and volume discount.", today - timedelta(days=2), Task.Priority.HIGH, Task.Status.OPEN, owner, OrganizationMembership.Role.ADMIN, "ali.ebrahimi@ariacloud.example", "Aria Cloud Annual Platform"),
            ("Prepare pricing deck for Kian Logistics", "Cover annual vs quarterly billing.", today + timedelta(days=2), Task.Priority.HIGH, Task.Status.IN_PROGRESS, manager, "", "hamid.ghorbani@kianlogistics.example", "Kian Logistics Regional Rollout"),
            ("Review tenant security checklist", "Group task for all platform admins.", today + timedelta(days=4), Task.Priority.MEDIUM, Task.Status.IN_PROGRESS, None, OrganizationMembership.Role.ADMIN, None, None),
            ("Schedule onboarding kickoff — Saman Labs", "Coordinate training calendar.", today + timedelta(days=1), Task.Priority.MEDIUM, Task.Status.OPEN, admin, OrganizationMembership.Role.MANAGER, "leila.shirazi@samanlabs.example", "Saman Labs Enterprise Suite"),
            ("Follow up on Behzad Retail discovery", "Confirm branch count and data sources.", today - timedelta(days=1), Task.Priority.MEDIUM, Task.Status.OPEN, member, "", "omid.rostami@behzadretail.example", "Behzad Retail Omnichannel CRM"),
            ("Audit weekly lead response SLA", "Assigned to manager group.", today + timedelta(days=5), Task.Priority.LOW, Task.Status.OPEN, None, OrganizationMembership.Role.MANAGER, None, None),
            ("Archive Kian migration notes", "Document postponement feedback.", today - timedelta(days=6), Task.Priority.LOW, Task.Status.COMPLETED, member, "", "sina.tehrani@kianlogistics.example", "Kian Legacy Migration"),
            ("Verify invoice payment for support add-on", "Completed after bank confirmation.", today - timedelta(days=3), Task.Priority.HIGH, Task.Status.COMPLETED, owner, OrganizationMembership.Role.OWNER, "maryam.soltani@ariacloud.example", "Aria Cloud Support Add-on"),
        ]
        tasks = {}
        for title, desc, due_date, priority, status, assigned_to, assigned_role, person_email, deal_title in task_specs:
            defaults = {
                "description": desc,
                "due_date": due_date,
                "priority": priority,
                "status": status,
                "assigned_to": assigned_to,
                "assigned_role": assigned_role,
                "person": people[person_email] if person_email else None,
                "deal": deals[deal_title] if deal_title else None,
            }
            if status == Task.Status.COMPLETED:
                defaults["completed_at"] = now - timedelta(days=1)
            task, _ = Task.objects.get_or_create(
                organization=org,
                title=title,
                defaults=defaults,
            )
            tasks[title] = task

        activity_specs = [
            (Activity.Type.CALL, "Negotiation call with Aria CTO", "Reviewed final pricing tiers and renewal clause.", now - timedelta(hours=4), owner, "ali.ebrahimi@ariacloud.example", "Aria Cloud Systems", None, "Aria Cloud Annual Platform", "Send revised contract to Aria Cloud"),
            (Activity.Type.MEETING, "Proposal walkthrough — Kian Logistics", "Walked through rollout milestones with ops team.", now - timedelta(days=1), manager, "hamid.ghorbani@kianlogistics.example", "Kian Logistics", None, "Kian Logistics Regional Rollout", "Prepare pricing deck for Kian Logistics"),
            (Activity.Type.EMAIL, "Sent welcome guide to Saman Labs", "Shared onboarding timeline and contact directory.", now - timedelta(days=2), admin, "leila.shirazi@samanlabs.example", "Saman Health Labs", None, "Saman Labs Enterprise Suite", "Schedule onboarding kickoff — Saman Labs"),
            (Activity.Type.NOTE, "Qualified referral notes — MedCare", "Customer needs multi-clinic reporting.", now - timedelta(days=2, hours=5), manager, None, None, "Clinic branch automation", None, None),
            (Activity.Type.INTERACTION, "API lead webhook verified", "Confirmed lead payload mapping and rate limits.", now - timedelta(days=3), member, None, None, "Fleet CRM API inquiry", None, None),
            (Activity.Type.MEETING, "Security checklist alignment", "Admins agreed on SSO and audit policy.", now - timedelta(days=3, hours=3), admin, None, None, None, None, "Review tenant security checklist"),
            (Activity.Type.CALL, "Discovery call — Behzad Retail", "Discussed store loyalty syncing needs.", now - timedelta(days=4), member, "omid.rostami@behzadretail.example", "Behzad Retail Group", None, "Behzad Retail Omnichannel CRM", None),
            (Activity.Type.EMAIL, "Technical specs sent to Nava Energy", "Attached deployment architecture sheet.", now - timedelta(days=5), manager, "fatemeh.nazari@navaenergy.example", "Nava Energy Tech", None, "Nava Energy Field Service", None),
            (Activity.Type.NOTE, "Monthly pipeline review summary", "Standalone internal retrospective note (no linked record).", now - timedelta(days=6), owner, None, None, None, None, None),
            (Activity.Type.INTERACTION, "Closed-won handoff meeting", "Transferred Aria support add-on to success team.", now - timedelta(days=1, hours=8), owner, "maryam.soltani@ariacloud.example", "Aria Cloud Systems", None, "Aria Cloud Support Add-on", "Verify invoice payment for support add-on"),
        ]
        for act_type, subject, desc, occurred_at, actor, person_email, comp_name, lead_title, deal_title, task_title in activity_specs:
            Activity.objects.get_or_create(
                organization=org,
                subject=subject,
                defaults={
                    "activity_type": act_type,
                    "description": desc,
                    "occurred_at": occurred_at,
                    "actor": actor,
                    "person": people[person_email] if person_email else None,
                    "company": companies[comp_name] if comp_name else None,
                    "lead": leads[lead_title] if lead_title else None,
                    "deal": deals[deal_title] if deal_title else None,
                    "task": tasks[task_title] if task_title else None,
                },
            )

    def _seed_pars_trading(self, org, users):
        manager = users["manager@zenocrm.local"]
        owner = users["owner@zenocrm.local"]
        today = timezone.localdate()
        now = timezone.now()

        c1, _ = Company.objects.get_or_create(
            organization=org,
            name="Caspian Export Co.",
            defaults={"industry": "Import/Export", "city": "Rasht", "phone": "+98 13 3322 1001", "email": "desk@caspianexport.example", "assigned_to": manager},
        )
        c2, _ = Company.objects.get_or_create(
            organization=org,
            name="Alborz Packaging",
            defaults={"industry": "Manufacturing", "city": "Karaj", "phone": "+98 26 3250 1002", "email": "sales@alborzpack.example", "assigned_to": manager},
        )
        p1, _ = Person.objects.get_or_create(
            organization=org,
            email="navid@caspianexport.example",
            defaults={"first_name": "Navid", "last_name": "Sharifi", "phone": "+98 911 500 1001", "job_title": "Export Manager", "assigned_to": manager},
        )
        p2, _ = Person.objects.get_or_create(
            organization=org,
            email="homa@alborzpack.example",
            defaults={"first_name": "Homa", "last_name": "Yousefi", "phone": "+98 912 500 1002", "job_title": "Commercial Director", "assigned_to": owner},
        )
        PersonCompanyRelation.objects.get_or_create(organization=org, person=p1, company=c1, defaults={"role_title": "Export Manager", "is_primary": True})
        PersonCompanyRelation.objects.get_or_create(organization=org, person=p2, company=c2, defaults={"role_title": "Commercial Director", "is_primary": True})

        Lead.objects.get_or_create(
            organization=org,
            title="Cross-border logistics inquiry",
            defaults={"first_name": "Soroush", "last_name": "Bayat", "email": "soroush@borderline.example", "phone": "+98 912 600 9001", "company_name": "BorderLine Trade", "source": Lead.Source.WEBSITE, "status": Lead.Status.NEW, "assigned_to": manager},
        )
        d1, _ = Deal.objects.get_or_create(
            organization=org,
            title="Caspian Annual Freight Contract",
            defaults={"amount": Decimal("21000.00"), "stage": Deal.Stage.PROPOSAL, "expected_close_date": today + timedelta(days=14), "person": p1, "company": c1, "owner": manager},
        )
        Deal.objects.get_or_create(
            organization=org,
            title="Alborz Carton Supply Q2",
            defaults={"amount": Decimal("8900.00"), "stage": Deal.Stage.QUALIFICATION, "expected_close_date": today + timedelta(days=28), "person": p2, "company": c2, "owner": owner},
        )
        t1, _ = Task.objects.get_or_create(
            organization=org,
            title="Confirm customs quote with Caspian",
            defaults={"due_date": today + timedelta(days=3), "priority": Task.Priority.HIGH, "status": Task.Status.IN_PROGRESS, "assigned_to": manager, "person": p1, "deal": d1},
        )
        Activity.objects.get_or_create(
            organization=org,
            subject="Initial commercial call — Caspian Export",
            defaults={"activity_type": Activity.Type.CALL, "description": "Aligned on shipping schedule.", "occurred_at": now - timedelta(hours=10), "actor": manager, "person": p1, "company": c1, "deal": d1, "task": t1},
        )
        Activity.objects.get_or_create(
            organization=org,
            subject="Internal workspace setup note",
            defaults={"activity_type": Activity.Type.NOTE, "description": "Pars Trading workspace initialized.", "occurred_at": now - timedelta(days=1), "actor": manager},
        )
