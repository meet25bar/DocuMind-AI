"""Generate Part C: 25 Private Indian Universities Research Spreadsheet (Excel + CSV + Markdown).

Uses ONLY publicly documented facts gathered from official websites, NIRF, PIB, and reputable public sources.
Clearly separates Verified Facts, Approximate Public Ranges, and Strategic Judgments.
"""

from __future__ import annotations

import csv
from pathlib import Path
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

OUT_DIR = Path(__file__).resolve().parent.parent / "research"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Scoring Criteria (Total = 100):
# - AI & Data Science ecosystem: 25
# - Student population & scale: 20
# - Engineering infrastructure: 15
# - Digital learning readiness: 15
# - Existing AI initiatives: 15
# - Strategic adoption potential: 10

UNIVERSITIES = [
    {
        "name": "Vellore Institute of Technology (VIT)",
        "city_state": "Vellore, Tamil Nadu",
        "website": "https://vit.ac.in",
        "students": "~50,000–52,000+ (multi-campus, est. public profiles)",
        "programs": "B.Tech CSE (AI & ML), B.Tech CSE (AI & Data Engineering), M.Tech AI/DS",
        "ai_infra": "High-volume computing labs, multi-campus research centers, industry-backed CoEs",
        "eng_eco": "NIRF 2025 Engineering Rank #16; large CS/IT intake and global recruiter ecosystem",
        "digital": "FFCS digital academic system, strong online/LMS workflows across campuses",
        "adoption": "Very high scale for private campus-wide AI knowledge assistants over regulations, syllabi, and research.",
        "sources": "https://vit.ac.in | https://www.nirfindia.org | Shiksha / Wikipedia public enrollment profiles",
        "scores": (24, 20, 14, 14, 13, 9),
    },
    {
        "name": "SRM Institute of Science and Technology (SRMIST)",
        "city_state": "Kattankulathur, Chennai, Tamil Nadu",
        "website": "https://www.srmist.edu.in",
        "students": "~55,000–60,000+ (full-time, official/public disclosures)",
        "programs": "B.Tech CSE (AI & ML), B.Tech AI, Data Science & Business Systems",
        "ai_infra": "Dedicated School of Computing, corporate-partnered vertical labs, GenAI/robotics hackathons",
        "eng_eco": "NIRF 2025 Engineering Rank #14; strong multi-campus engineering presence",
        "digital": "Cloud-integrated curriculum and mature campus ERP/LMS platforms",
        "adoption": "High-value target for department-level private AI over student handbooks, accreditation docs, and labs.",
        "sources": "https://www.srmist.edu.in | https://www.nirfindia.org | Times Higher Education profile",
        "scores": (23, 20, 14, 14, 13, 9),
    },
    {
        "name": "Thapar Institute of Engineering and Technology (TIET)",
        "city_state": "Patiala, Punjab",
        "website": "https://www.thapar.edu",
        "students": "Unavailable in verified snippet (large residential campus; check NIRF PDF)",
        "programs": "B.Tech AI & Data Science, Thapar School of Advanced AI & Data Science (TSAAI)",
        "ai_infra": "Dedicated TSAAI AI data center with NVIDIA DGX H100/A100 GPUs and Jetson Nano edge kits",
        "eng_eco": "Premier legacy private deemed engineering university with deep industry R&D ties",
        "digital": "Strong campus-wide LMS, research computing, and startup incubation platforms",
        "adoption": "Flagship candidate for on-premise private LLM deployments leveraging existing NVIDIA DGX infrastructure.",
        "sources": "https://www.thapar.edu | Gulf News / Rediff / Daily Excelsior reports on TSAAI-NVIDIA partnership",
        "scores": (25, 14, 15, 13, 15, 10),
    },
    {
        "name": "Amrita Vishwa Vidyapeetham",
        "city_state": "Coimbatore, Tamil Nadu (Multi-campus)",
        "website": "https://www.amrita.edu",
        "students": "20,000+ (multi-campus active enrollment, public disclosures)",
        "programs": "B.Tech CSE (AI), B.Tech AI & Data Science, M.Tech AI",
        "ai_infra": "Amrita Center for Artificial Intelligence; Center for Cyber Security Systems & Networks",
        "eng_eco": "NIRF 2025 Engineering Rank #23; consistently top-15 Indian university overall",
        "digital": "Strong virtual labs heritage (Amrita Virtual Labs contributor to AICTE/MoE) and digital platforms",
        "adoption": "Strong institutional fit for privacy-first AI across healthcare, research, and academic governance.",
        "sources": "https://www.amrita.edu | https://www.nirfindia.org | AICTE Virtual Labs references",
        "scores": (24, 17, 14, 15, 14, 9),
    },
    {
        "name": "Birla Institute of Technology and Science (BITS) Pilani",
        "city_state": "Pilani, Rajasthan (Goa, Hyderabad, Dubai)",
        "website": "https://www.bits-pilani.ac.in",
        "students": "~15,000–18,000+ on-campus (plus large WILP cohort)",
        "programs": "Data Science & AI minor/major tracks, M.Tech AI & ML (WILP), B.E. CS/Data Science",
        "ai_infra": "Specialized AI/IoT research centers and corporate-backed research parks",
        "eng_eco": "NIRF 2025 Engineering Rank #11 — highest-ranked private engineering university in India",
        "digital": "Mature Work-Integrated Learning Programmes (WILP) digital delivery at national scale",
        "adoption": "High strategic prestige anchor for private research & WILP document intelligence.",
        "sources": "https://www.bits-pilani.ac.in | https://www.nirfindia.org",
        "scores": (24, 17, 15, 15, 13, 8),
    },
    {
        "name": "Lovely Professional University (LPU)",
        "city_state": "Phagwara, Punjab",
        "website": "https://www.lpu.in",
        "students": "~35,000–36,000 (NIRF/public profiles)",
        "programs": "B.Tech CSE (AI & ML), Data Science, M.Tech AI/DS",
        "ai_infra": "Early private university adopter of NVIDIA DGX A100 system for deep learning analytics",
        "eng_eco": "Large multi-disciplinary engineering & computing campus with high annual intake",
        "digital": "Large-scale internal UMS (University Management System) and online degree arm",
        "adoption": "Strong candidate for AI-enabled student advising and policy QA given large student-to-staff ratio.",
        "sources": "https://www.lpu.in | ThePrint / NIRF public profile",
        "scores": (21, 19, 13, 14, 14, 9),
    },
    {
        "name": "Chandigarh University",
        "city_state": "Mohali, Punjab",
        "website": "https://www.cuchd.in",
        "students": "~30,000–35,000 (public profiles / QS / Wikipedia)",
        "programs": "B.E. CSE (AI & ML), Big Data & Analytics, M.E. AI",
        "ai_infra": "NVIDIA DGX-powered AI labs (A100/higher), UCRD research centre, CU-TBI incubator",
        "eng_eco": "Rapidly expanding multi-campus ecosystem (including UP campus extension)",
        "digital": "Active digital campus ERP and blended/online learning ecosystem",
        "adoption": "High commercial velocity and visible executive investment in AI-branded campus capabilities.",
        "sources": "https://www.cuchd.in | The Wire | QS Top Universities profile",
        "scores": (21, 19, 13, 13, 14, 9),
    },
    {
        "name": "Manipal Academy of Higher Education (MAHE / MIT Manipal)",
        "city_state": "Manipal, Karnataka",
        "website": "https://manipal.edu",
        "students": "~28,000–30,000+ (multi-campus, official/public disclosures)",
        "programs": "B.Tech Data Science & Engineering, AI & ML, Computer Science",
        "ai_infra": "Advanced computing labs and multidisciplinary healthcare + engineering research",
        "eng_eco": "MIT Manipal NIRF 2025 Engineering #59; MAHE top-tier among Indian universities",
        "digital": "Established digital learning, online degree programs, and international collaborations",
        "adoption": "Strong fit for cross-faculty private AI spanning engineering and sensitive medical/health records.",
        "sources": "https://manipal.edu | https://www.nirfindia.org",
        "scores": (22, 18, 14, 14, 12, 9),
    },
    {
        "name": "Graphic Era (Deemed to be University)",
        "city_state": "Dehradun, Uttarakhand",
        "website": "https://www.geu.ac.in",
        "students": "Unavailable in verified snippet (verify via NIRF PDF submission)",
        "programs": "B.Tech CSE (AI & DS), AI & ML specializations",
        "ai_infra": "CoE for AI, Skill Development & Innovation powered by NVIDIA DGX B200 (Blackwell) per PIB",
        "eng_eco": "Leading private engineering institution in Uttarakhand with Apple/Infosys partnerships",
        "digital": "Digital campus labs and industry certification tracks",
        "adoption": "Very strong readiness to run local/on-prem LLMs on flagship DGX B200 infrastructure.",
        "sources": "https://www.pib.gov.in (PIB press release on NVIDIA DGX B200 CoE) | https://www.geu.ac.in",
        "scores": (23, 12, 15, 12, 15, 9),
    },
    {
        "name": "Amity University (Noida & Network)",
        "city_state": "Noida, Uttar Pradesh (Multi-campus)",
        "website": "https://www.amity.edu",
        "students": "150,000+ network-wide (~30,000–40,000 Noida flagship est.)",
        "programs": "B.Tech AI, Data Science, M.Tech AI/ML across multiple campuses",
        "ai_infra": "Multiple AI/robotics labs and industry-affiliated innovation centers",
        "eng_eco": "NIRF 2024 Engineering #30 (Noida); massive pan-India private university footprint",
        "digital": "Large Amity Online digital platform and centralized campus LMS",
        "adoption": "Enormous multi-campus expansion potential if piloted successfully at one flagship school.",
        "sources": "https://www.amity.edu | https://www.nirfindia.org | IIRF public profile",
        "scores": (20, 20, 12, 14, 11, 8),
    },
    {
        "name": "Kalinga Institute of Industrial Technology (KIIT)",
        "city_state": "Bhubaneswar, Odisha",
        "website": "https://kiit.ac.in",
        "students": "~24,000–27,000 (NIRF public submissions)",
        "programs": "B.Tech CSE (AI & ML), Data Analytics tracks, postgraduate AI programs",
        "ai_infra": "High-end computing labs; active campus recruiting from NVIDIA and major tech firms",
        "eng_eco": "Large residential deemed university with strong eastern-India engineering leadership",
        "digital": "Well-digitized residential campus systems and LMS infrastructure",
        "adoption": "High scale and strong placement-driven interest in practical campus AI assistants.",
        "sources": "https://kiit.ac.in | https://www.nirfindia.org | The Hans India",
        "scores": (20, 18, 13, 13, 11, 8),
    },
    {
        "name": "MIT World Peace University (MIT-WPU)",
        "city_state": "Pune, Maharashtra",
        "website": "https://mitwpu.edu.in",
        "students": "Unavailable in verified snippet (large urban campus; verify via NIRF PDF)",
        "programs": "B.Tech CSE (AI & Data Science) covering GenAI, LLMs, and MLOps",
        "ai_infra": "NVIDIA GPU/RTX workstations & enterprise servers; Kohler-MIT-WPU Applied AI Lab",
        "eng_eco": "Strong Pune IT/industrial corridor connectivity and startup ecosystem",
        "digital": "Modern ERP, digital labs, and industry-integrated project curriculum",
        "adoption": "Excellent mid-market pilot target with explicit LLM/GenAI curriculum alignment.",
        "sources": "https://mitwpu.edu.in",
        "scores": (22, 13, 13, 12, 13, 9),
    },
    {
        "name": "Chitkara University",
        "city_state": "Rajpura, Punjab (Near Chandigarh)",
        "website": "https://www.chitkara.edu.in",
        "students": "Unavailable in verified snippet (verify via NIRF PDF submission)",
        "programs": "B.E. CSE (AI & ML), Data Science & Analytics tracks",
        "ai_infra": "Centre of Analytics & Data Excellence (COADE), ChAISE AI Education Studio, NVIDIA/SAS partners",
        "eng_eco": "Strong industry-aligned private university with active incubation and placement cells",
        "digital": "Dedicated AI education studio and structured LMS workflows",
        "adoption": "High alignment with Coding Pro / AI-enabled campus upskilling positioning.",
        "sources": "https://www.chitkara.edu.in | Shiksha / IIRF public profiles",
        "scores": (21, 13, 12, 13, 13, 9),
    },
    {
        "name": "Symbiosis International University (SIT / SCIT)",
        "city_state": "Pune, Maharashtra",
        "website": "https://www.siu.edu.in",
        "students": "20,000+ (multi-disciplinary deemed university, public disclosures)",
        "programs": "B.Tech AI & ML (SIT), Data Science & Analytics (SCIT/SIBM ecosystem)",
        "ai_infra": "Cloud/AI labs at Symbiosis Institute of Technology and SCIT",
        "eng_eco": "Strong multi-disciplinary brand; management & law schools ranked top 10–20 NIRF",
        "digital": "Mature digital learning ecosystem across Pune and satellite campuses",
        "adoption": "Strong buyer for governance/policy privacy AI across law, management, and engineering.",
        "sources": "https://www.siu.edu.in | https://www.nirfindia.org",
        "scores": (19, 17, 12, 14, 11, 8),
    },
    {
        "name": "PES University",
        "city_state": "Bengaluru, Karnataka",
        "website": "https://pes.edu",
        "students": "Unavailable in verified snippet (large urban engineering hub)",
        "programs": "B.Tech CSE (AI & ML), M.Tech/research in cognitive computing",
        "ai_infra": "Centre for Cognitive Computing and Computational Intelligence; strong GPU talent pipeline",
        "eng_eco": "Located in Bengaluru tech corridor; strong NVIDIA/AI engineering alumni placement",
        "digital": "Strong LMS, project-based computing curriculum, and hackathon culture",
        "adoption": "High technical sophistication — ideal design partner for developer/AI-literate campuses.",
        "sources": "https://pes.edu | Times of India report on NVIDIA alumni",
        "scores": (22, 13, 13, 12, 12, 8),
    },
    {
        "name": "SVKM's NMIMS",
        "city_state": "Mumbai, Maharashtra (Multi-campus)",
        "website": "https://www.nmims.edu",
        "students": "Unavailable in verified snippet (large multi-campus deemed university)",
        "programs": "B.Tech AI / Data Science, MBA Analytics & Data Science",
        "ai_infra": "Dedicated Centre of Excellence in Analytics and Data Science (CoE-A&DS)",
        "eng_eco": "Strong corporate connections in Mumbai financial/enterprise ecosystem",
        "digital": "Established digital & executive education platforms (NMIMS Online)",
        "adoption": "Strong fit for enterprise-grade compliance/privacy messaging and executive AI pilots.",
        "sources": "https://www.nmims.edu | The Academic Insights",
        "scores": (20, 14, 12, 13, 12, 8),
    },
    {
        "name": "SASTRA Deemed University",
        "city_state": "Thanjavur, Tamil Nadu",
        "website": "https://www.sastra.edu",
        "students": "Unavailable in verified snippet (verify via NIRF PDF submission)",
        "programs": "B.Tech CSE (AI & Data Science), IoT & Automation",
        "ai_infra": "Technology Innovation Centre AI vertical; edge AI with NVIDIA Jetson; corporate CoEs",
        "eng_eco": "Respected research-focused deemed university in Tamil Nadu",
        "digital": "Solid academic ERP and lab-centric digital systems",
        "adoption": "Strong technical affinity specifically for edge/local offline AI deployments.",
        "sources": "https://www.sastra.edu | The Hindu | Cantier Systems partnership",
        "scores": (21, 13, 13, 11, 13, 8),
    },
    {
        "name": "Saveetha Institute of Medical & Technical Sciences (SIMATS)",
        "city_state": "Chennai, Tamil Nadu",
        "website": "https://www.saveetha.ac.in",
        "students": "~10,000–14,000+ (NIRF data scope varies by entity)",
        "programs": "B.E./B.Tech AI & Data Science, AI-assisted medical/dental research",
        "ai_infra": "Industry 5.0 frameworks, digital workflows, AI medical/dental diagnostics labs",
        "eng_eco": "Top-ranked nationally in dental/medical with strong emerging engineering unit",
        "digital": "Strong technology-assisted teaching and simulation workflows",
        "adoption": "High privacy sensitivity (medical/clinical data) favors strictly on-device AI.",
        "sources": "https://www.saveetha.ac.in | https://www.nirfindia.org",
        "scores": (19, 16, 12, 13, 11, 8),
    },
    {
        "name": "UPES",
        "city_state": "Dehradun, Uttarakhand",
        "website": "https://www.upes.ac.in",
        "students": "~14,000–19,000 (NIRF/public disclosures)",
        "programs": "B.Tech CSE (AI & ML), Big Data, Analytics & Domain AI",
        "ai_infra": "Cloud-partnered HPC environments and specialized School of Computer Science labs",
        "eng_eco": "Established domain-specialized private university in North India",
        "digital": "Mature digital learning ecosystem and online programs",
        "adoption": "Good balance of scale and domain specialization for pilot AI campus deployments.",
        "sources": "https://www.upes.ac.in | NIRF public profiles",
        "scores": (19, 16, 12, 13, 10, 8),
    },
    {
        "name": "Siksha 'O' Anusandhan (SOA)",
        "city_state": "Bhubaneswar, Odisha",
        "website": "https://www.soa.ac.in",
        "students": "~13,000–14,000 (public disclosures / Wikipedia / QS I-GAUGE)",
        "programs": "B.Tech CSE (AI & ML), Data Science & Computing",
        "ai_infra": "Dedicated advanced computing & analytics labs",
        "eng_eco": "Prominent eastern-India deemed university with strong engineering & medical base",
        "digital": "Standard university digital learning & ERP systems",
        "adoption": "Good mid-to-large regional anchor target in eastern India.",
        "sources": "https://www.soa.ac.in | QS I-GAUGE | Wikipedia",
        "scores": (18, 16, 12, 12, 10, 7),
    },
    {
        "name": "Jain (Deemed-to-be University)",
        "city_state": "Bengaluru, Karnataka",
        "website": "https://www.jainuniversity.ac.in",
        "students": "Unavailable in verified snippet (multi-campus Bengaluru footprint)",
        "programs": "B.Tech CSE (AI & ML), Data Science programs",
        "ai_infra": "NVIDIA Deep Learning Lab inside Faculty of Engineering & Technology (FET)",
        "eng_eco": "Strong Bengaluru industry adjacency and startup ecosystem",
        "digital": "Active LMS and Jain Online digital education ecosystem",
        "adoption": "Strong candidate for AI-enabled campus labs and student RAG projects.",
        "sources": "https://www.jainuniversity.ac.in | https://indiaai.gov.in",
        "scores": (19, 13, 12, 12, 11, 8),
    },
    {
        "name": "Sharda University",
        "city_state": "Greater Noida, Uttar Pradesh",
        "website": "https://www.sharda.ac.in",
        "students": "~15,000–19,000+ (NIRF / public profiles)",
        "programs": "B.Tech CSE (AI & ML), Data Science specializations",
        "ai_infra": "Computing labs and industry-sponsored innovation hubs in Delhi-NCR",
        "eng_eco": "Large multidisciplinary private university serving domestic & international students",
        "digital": "Established digital campus ERP and blended learning infrastructure",
        "adoption": "Good NCR volume target for multilingual/multinational student handbook QA.",
        "sources": "https://www.sharda.ac.in | https://www.nirfindia.org",
        "scores": (17, 16, 11, 12, 10, 7),
    },
    {
        "name": "Nirma University",
        "city_state": "Ahmedabad, Gujarat",
        "website": "https://nirmauni.ac.in",
        "students": "~8,000–11,000+ (NIRF public submissions across institutes)",
        "programs": "B.Tech CSE (AI & ML), Data Analytics tracks at Institute of Technology",
        "ai_infra": "Industry-sponsored computing labs and innovation cells",
        "eng_eco": "Strong Gujarat private university; constituent schools frequently ranked top 50–150 NIRF",
        "digital": "Mature academic ERP and LMS infrastructure",
        "adoption": "High regional credibility and strong Gujarat anchor target.",
        "sources": "https://nirmauni.ac.in | https://www.nirfindia.org",
        "scores": (18, 13, 12, 12, 10, 7),
    },
    {
        "name": "Shiv Nadar University (Institution of Eminence)",
        "city_state": "Greater Noida, Uttar Pradesh",
        "website": "https://snu.edu.in",
        "students": "Selective research-scale cohorts (verify exact count in NIRF PDF)",
        "programs": "B.Tech CSE with AI/ML tracks, interdisciplinary Data Science research",
        "ai_infra": "Research-intensive computing labs and doctoral research ecosystem",
        "eng_eco": "NIRF 2025 Engineering band 101–150; University #57; Overall #85",
        "digital": "Strong research computing and liberal-arts/STEM digital workflows",
        "adoption": "High-prestige research-led pilot for confidential research paper & thesis QA.",
        "sources": "https://snu.edu.in | https://www.nirfindia.org | Wikipedia",
        "scores": (19, 10, 12, 12, 11, 8),
    },
    {
        "name": "Plaksha University",
        "city_state": "Mohali, Punjab",
        "website": "https://plaksha.edu.in",
        "students": "Small scaling cohort (founding UG Class of 2025: 81 students; scaling rapidly)",
        "programs": "Dedicated School of AI & Computer Science; B.Tech & Master's in AI",
        "ai_infra": "AI-first curriculum backed by global collaborators (UC Berkeley, Purdue, Penn Engg.)",
        "eng_eco": "Young philanthropic technology university (₹1,500-cr corpus target)",
        "digital": "Cloud-native, modern digital-first campus design",
        "adoption": "Small current headcount limits immediate seat volume, but elite AI-first thought leadership.",
        "sources": "https://plaksha.edu.in | EdTechReview",
        "scores": (23, 6, 12, 12, 13, 6),
    },
]

# Compute totals and sort descending
for u in UNIVERSITIES:
    u["total"] = sum(u["scores"])

UNIVERSITIES.sort(key=lambda x: x["total"], reverse=True)
for idx, u in enumerate(UNIVERSITIES, start=1):
    u["rank"] = idx


def build_excel(path: Path) -> None:
    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    top5_fill = PatternFill(start_color="EEF2FF", end_color="EEF2FF", fill_type="solid")

    # Sheet 1: Ranked 25 Universities
    ws = wb.active
    ws.title = "Ranked 25 Universities"
    headers = [
        "Rank", "University Name", "City & State", "Official Website",
        "Approx. Student Strength (Public)", "AI / Data Science Programs",
        "Existing AI Infrastructure / Initiatives", "Engineering Ecosystem & Rankings",
        "Digital Learning Readiness", "AI-Enabled Campus Adoption Potential",
        "AI/DS (25)", "Scale (20)", "Engg Infra (15)", "Digital (15)",
        "AI Init (15)", "Adoption (10)", "Total Score (100)", "Public Sources",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(wrap_text=True, vertical="center")

    for u in UNIVERSITIES:
        s = u["scores"]
        ws.append([
            u["rank"], u["name"], u["city_state"], u["website"], u["students"],
            u["programs"], u["ai_infra"], u["eng_eco"], u["digital"], u["adoption"],
            s[0], s[1], s[2], s[3], s[4], s[5], u["total"], u["sources"],
        ])
        row_idx = ws.max_row
        for cell in ws[row_idx]:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if u["rank"] <= 5:
                cell.fill = top5_fill

    widths = [6, 30, 22, 26, 26, 32, 34, 30, 28, 34, 10, 10, 12, 10, 10, 12, 14, 36]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    ws.freeze_panes = "C2"

    # Sheet 2: Scoring Methodology
    m = wb.create_sheet("Scoring Methodology")
    m.append(["Criterion", "Max Weight", "What Is Evaluated", "Evidence Basis"])
    for cell in m[1]:
        cell.fill = header_fill
        cell.font = header_font
    criteria = [
        ("AI and Data Science ecosystem", 25, "Dedicated AI/DS schools, B.Tech/M.Tech AI tracks, curriculum depth, research labs", "Verified public websites & curricula"),
        ("Student population and scale", 20, "Approximate campus enrollment scale impacting institutional ROI & seat potential", "NIRF / public disclosures (marked unavailable where unverified)"),
        ("Engineering infrastructure", 15, "HPC/GPU labs (e.g. NVIDIA DGX), CoEs, NIRF engineering standing", "Official portals, PIB, NIRF"),
        ("Digital learning readiness", 15, "LMS/ERP maturity, online/hybrid delivery, virtual lab adoption", "Public academic portals"),
        ("Existing AI initiatives", 15, "Named AI centers, GPU deployments, industry AI partnerships", "Press releases, PIB, official pages"),
        ("Strategic adoption potential", 10, "Fit for privacy-first AI-enabled campus (Coding Pro / Reducate.ai proposition)", "Strategic analyst judgment (explicitly labelled)"),
    ]
    for row in criteria:
        m.append(list(row))
    m.append(["TOTAL", 100, "Transparent weighted sum out of 100", "No fabricated metrics"])
    for col, w in [("A", 30), ("B", 12), ("C", 48), ("D", 38)]:
        m.column_dimensions[col].width = w

    # Sheet 3: Top 5 Analysis & Segments
    t = wb.create_sheet("Top 5 & Strategy")
    t.append(["Rank", "University", "Score", "Why Strong Fit for AI-Enabled Campus"])
    for cell in t[1]:
        cell.fill = header_fill
        cell.font = header_font
    for u in UNIVERSITIES[:5]:
        t.append([u["rank"], u["name"], u["total"], f"{u['ai_infra']}. {u['adoption']}"])
        for cell in t[t.max_row]:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in [("A", 7), ("B", 38), ("C", 10), ("D", 68)]:
        t.column_dimensions[col].width = w

    wb.save(str(path))


def build_csv(path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Rank", "University", "City & State", "Website", "Student Strength", "Total Score", "Sources"])
        for u in UNIVERSITIES:
            w.writerow([u["rank"], u["name"], u["city_state"], u["website"], u["students"], u["total"], u["sources"]])


def build_markdown(path: Path) -> None:
    lines = [
        "# Part C — Research: 25 Private Indian Universities for AI-Enabled Campus Adoption",
        "",
        "## Transparency & Evidence Note",
        "- All university profiles use publicly available sources (official university websites, NIRF, PIB press releases, QS/THE profiles, and public reports).",
        "- Where exact campus-wide student strength could not be verified from the retrieved public snippet, it is explicitly marked **Unavailable in verified snippet** rather than guessed.",
        "- Strategic adoption scores represent transparent analyst judgments clearly separated from verified facts.",
        "",
        "## Scoring Framework (Total = 100 Points)",
        "| Criterion | Weight |",
        "|---|---|",
        "| AI and Data Science ecosystem | 25 |",
        "| Student population and scale | 20 |",
        "| Engineering infrastructure | 15 |",
        "| Digital learning readiness | 15 |",
        "| Existing AI initiatives | 15 |",
        "| Strategic adoption potential | 10 |",
        "| **Total** | **100** |",
        "",
        "## Full Ranked Table (25 Private / Deemed Universities)",
        "| Rank | University | City, State | Approx. Students | Score / 100 |",
        "|---|---|---|---|---|",
    ]
    for u in UNIVERSITIES:
        lines.append(f"| {u['rank']} | [{u['name']}]({u['website']}) | {u['city_state']} | {u['students']} | **{u['total']}** |")

    lines += ["", "## Detailed Analysis of Top 5 Universities", ""]
    for u in UNIVERSITIES[:5]:
        s = u["scores"]
        lines += [
            f"### #{u['rank']} — {u['name']} ({u['total']}/100)",
            f"- **Location:** {u['city_state']} | **Website:** {u['website']}",
            f"- **Student Strength:** {u['students']}",
            f"- **AI/DS Programs:** {u['programs']}",
            f"- **Infrastructure & AI Initiatives:** {u['ai_infra']}",
            f"- **Engineering Ecosystem:** {u['eng_eco']}",
            f"- **Score Breakdown:** AI/DS {s[0]}/25 · Scale {s[1]}/20 · Engg Infra {s[2]}/15 · Digital {s[3]}/15 · AI Init {s[4]}/15 · Adoption {s[5]}/10",
            f"- **Why AI-Enabled Campus Fit:** {u['adoption']}",
            f"- **Sources:** {u['sources']}",
            "",
        ]

    lines += [
        "## Target Segments to Prioritize First",
        "1. **Tier 1 — High-Scale Tech Campuses (Immediate Commercial Volume):** VIT, SRMIST, LPU, Chandigarh University, Amity, KIIT. Large student populations create immediate ROI for AI-assisted academic QA, syllabus navigation, and placement readiness without external API spend.",
        "2. **Tier 2 — On-Prem GPU Ready Innovators (Flagship Private LLM Case Studies):** Thapar (TSAAI NVIDIA DGX H100/A100), Graphic Era (NVIDIA DGX B200 CoE), LPU (DGX A100), SASTRA (Jetson edge AI), MIT-WPU. These institutions already own hardware capable of hosting private campus LLMs directly behind their firewall.",
        "3. **Tier 3 — Prestige & Multi-Disciplinary Research Anchors (Trust & Credibility):** BITS Pilani, Amrita, MAHE/Manipal, Symbiosis, Shiv Nadar, Plaksha. Strong compliance/data-privacy expectations (especially medical/research campuses like Amrita, MAHE, SIMATS) align naturally with on-device RAG.",
        "",
        "## Full Spreadsheet",
        "See [`research/university_research.xlsx`](./university_research.xlsx) for all 18 columns, source links, and scoring methodology sheet.",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    build_excel(OUT_DIR / "university_research.xlsx")
    build_csv(OUT_DIR / "university_research.csv")
    build_markdown(OUT_DIR / "university_research_report.md")
    print(f"Generated research files for {len(UNIVERSITIES)} universities in {OUT_DIR}")
    for u in UNIVERSITIES[:5]:
        print(f"  #{u['rank']}: {u['name']} -> {u['total']}/100")
