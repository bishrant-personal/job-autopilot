"""Adjacent roles: jobs with other titles whose daily work, skills and requirements overlap with a target role.

A starting map, not the answer. Claude trims it against what the person has really done
(skills/job-autopilot/references/adjacent-roles.md). Each family lists titles close enough that
someone doing one is a believable applicant for the others, with what they share. The order inside a
family runs roughly from one neighbour to the next, so titles listed near each other are closest.
"""
import re

FAMILIES = {
    "visual design": ("layout, typography, brand assets, Adobe tools", [
        "Graphic Designer", "Visual Designer", "Brand Designer", "Marketing Designer", "Communication Designer",
        "Digital Designer", "Social Media Designer", "Presentation Designer", "Production Designer", "Packaging Designer",
        "Print Designer", "Editorial Designer", "Illustrator", "Creative Designer", "Multimedia Designer", "Art Director"]),
    "digital product design": ("user flows, interface design, prototyping, Figma", [
        "Product Designer", "UX Designer", "UI Designer", "UX/UI Designer", "Interaction Designer", "Web Designer",
        "Design Systems Designer", "Service Designer", "UX Researcher", "UX Writer", "Visual Designer"]),
    "motion and video": ("editing, storytelling, After Effects and Premiere", [
        "Motion Designer", "Motion Graphics Designer", "Video Editor", "Multimedia Designer", "Animator", "Videographer", "Content Creator"]),
    "content and writing": ("clear writing, research, editing for an audience", [
        "Copywriter", "Content Writer", "Content Strategist", "Content Designer", "UX Writer", "Editor", "Technical Writer",
        "Communications Specialist", "Social Media Manager"]),
    "marketing": ("campaigns, channels, reporting on results", [
        "Marketing Manager", "Digital Marketing Specialist", "Marketing Coordinator", "Content Marketing Manager", "Social Media Manager",
        "Brand Manager", "Growth Marketer", "Email Marketing Specialist", "SEO Specialist", "Campaign Manager", "Product Marketing Manager"]),
    "web and software": ("building and shipping software, code review, debugging", [
        "Frontend Developer", "Frontend Engineer", "Web Developer", "Full Stack Developer", "Software Engineer", "UI Engineer",
        "Backend Developer", "Mobile Developer", "Design Engineer"]),
    "cloud and systems": ("infrastructure, automation, reliability", [
        "DevOps Engineer", "Site Reliability Engineer", "Cloud Engineer", "Platform Engineer", "Systems Administrator", "Infrastructure Engineer"]),
    "testing and support": ("finding and explaining problems, product knowledge", [
        "QA Engineer", "QA Analyst", "Test Engineer", "Technical Support Engineer", "Support Specialist", "Implementation Specialist"]),
    "data": ("SQL, analysis, reporting, explaining numbers", [
        "Data Analyst", "Business Intelligence Analyst", "Product Analyst", "Business Analyst", "Reporting Analyst", "Marketing Analyst",
        "Analytics Engineer", "Data Scientist", "Data Engineer"]),
    "product and projects": ("planning, requirements, keeping teams aligned", [
        "Product Manager", "Product Owner", "Business Analyst", "Project Manager", "Program Manager", "Project Coordinator",
        "Scrum Master", "Delivery Manager", "Operations Manager"]),
    "customer facing": ("client relationships, problem solving, product knowledge", [
        "Customer Success Manager", "Account Manager", "Customer Support Specialist", "Onboarding Specialist", "Implementation Specialist",
        "Account Executive", "Client Services Manager", "Community Manager"]),
    "sales": ("prospecting, pitching, closing, CRM", [
        "Account Executive", "Sales Representative", "Sales Development Representative", "Business Development Manager", "Account Manager",
        "Partnerships Manager", "Sales Manager"]),
    "people": ("hiring, onboarding, employee questions", [
        "HR Generalist", "HR Coordinator", "Recruiter", "Talent Acquisition Specialist", "People Operations Specialist", "HR Business Partner",
        "Office Manager"]),
    "finance": ("books, reconciliations, reporting, spreadsheets", [
        "Accountant", "Staff Accountant", "Bookkeeper", "Accounts Payable Specialist", "Payroll Specialist", "Financial Analyst",
        "Finance Manager", "Auditor"]),
    "office and operations": ("scheduling, records, keeping things running", [
        "Administrative Assistant", "Executive Assistant", "Office Manager", "Operations Coordinator", "Operations Associate",
        "Project Coordinator", "Virtual Assistant", "Data Entry Specialist"]),
    "supply chain": ("stock, suppliers, shipments", [
        "Supply Chain Analyst", "Logistics Coordinator", "Inventory Specialist", "Procurement Specialist", "Buyer", "Warehouse Supervisor",
        "Operations Coordinator"]),
    "teaching and training": ("explaining, course material, learners", [
        "Teacher", "Instructional Designer", "Learning Designer", "Corporate Trainer", "Curriculum Developer", "Tutor", "Training Coordinator"]),
    "hospitality": ("guests, service, running shifts", [
        "Hotel Manager", "Guest Relations Manager", "Front Desk Agent", "Event Coordinator", "Restaurant Manager", "Reservations Agent"]),
}
LEVEL = {"senior", "sr", "junior", "jr", "lead", "staff", "principal", "head", "of", "and", "the", "a", "mid", "level", "associate", "remote"}


def core(title):
    return frozenset(re.findall(r"[a-z0-9+#]+", str(title).lower())) - LEVEL


def suggest(roles, limit=8):
    """[{role, from, shares}] for the target roles, nearest first, without the targets themselves."""
    targets, out, seen = [core(r) for r in roles], [], set()
    ranked = []
    for target, t in zip(roles, targets):
        if not t:
            continue
        for family, (shares, titles) in FAMILIES.items():
            at = next((i for i, x in enumerate(titles) if core(x) == t), None)
            if at is None:
                continue
            for i, title in enumerate(titles):
                ranked.append((abs(i - at), title, target, shares))
    for _, title, target, shares in sorted(ranked, key=lambda x: x[0]):
        c = core(title)
        if c in targets or c in seen:
            continue
        seen.add(c)
        out.append({"role": title, "from": target, "shares": shares})
    return out[:limit]
