import streamlit as st
import time
import json
import os
import random
import copy
import base64
from datetime import datetime
from zoneinfo import ZoneInfo

try:
    from supabase import create_client
except ImportError:
    create_client = None

# თბილისის დროის სარტყელი
TBILISI_TZ = ZoneInfo("Asia/Tbilisi")

def get_now():
    return datetime.now(TBILISI_TZ)

# გვერდის კონფიგურაცია
st.set_page_config(
    page_title="GameOfUs: Family Edition",
    page_icon="⭐",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ==========================================
# 🗄️ Supabase კლიენტი (Secrets-იდან)
# ==========================================
@st.cache_resource
def get_supabase_client():
    if create_client is None:
        return None
    try:
        url = st.secrets.get("SUPABASE_URL")
        key = st.secrets.get("SUPABASE_KEY") or st.secrets.get("SUPABASE_ANON_KEY")
        if (not url or not key) and "supabase" in st.secrets:
            sb_sec = st.secrets["supabase"]
            url = url or sb_sec.get("url")
            key = key or sb_sec.get("key")
    except Exception:
        return None
    if not url or not key:
        return None
    try:
        return create_client(url, key)
    except Exception as e:
        st.session_state["last_db_error"] = f"Supabase init error: {e}"
        return None

SUPABASE_TABLE = "user_profiles"

# ==========================================
# 🖼️ მთავარი გვერდის ნახატის ჩატვირთვა
# ==========================================
HERO_IMAGE_PATH = "IMG_20260305_191534~2.jpg"

def get_base64_image(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return None

# ==========================================
# 🎨 ნათელი, თბილი და ჰაეროვანი CSS დიზაინი
# ==========================================
def inject_custom_css():
    img_base64 = get_base64_image(HERO_IMAGE_PATH)

    if img_base64:
        banner_css = f"""
        .hero-banner {{
            width: 100%;
            height: 195px;
            background-image: linear-gradient(to bottom, rgba(255, 253, 248, 0.04), rgba(255, 253, 248, 0.22)), url("data:image/jpeg;base64,{img_base64}");
            background-size: cover;
            background-position: center 15%;
            filter: brightness(1.24) contrast(1.06) saturate(1.2);
            border-radius: 18px;
            margin-bottom: 0.95rem;
            box-shadow: 0 6px 18px rgba(245, 158, 11, 0.14);
            border: 1px solid #F3E8C8;
        }}
        @media (max-width: 768px) {{
            .hero-banner {{
                height: 165px;
                background-position: center 18%;
                margin-bottom: 0.75rem;
            }}
        }}
        """
    else:
        banner_css = """
        .hero-banner {
            display: none;
        }
        """

    st.markdown(f"""
    <style>
        .stApp {{
            background-color: #FFFDF8;
            color: #1E293B;
        }}
        .block-container {{
            padding-top: 2.3rem !important;
            padding-bottom: 2rem !important;
        }}
        @media (max-width: 768px) {{
            .block-container {{
                padding-top: 2.6rem !important;
            }}
        }}
        {banner_css}
        h1, h2, h3 {{
            color: #1E293B !important;
            font-weight: 700 !important;
            letter-spacing: -0.02em;
        }}
        .game-card {{
            background-color: #FFFFFF;
            padding: 1.25rem 1.5rem;
            border-radius: 16px;
            border: 1px solid #F3ECE0;
            box-shadow: 0 4px 14px rgba(245, 158, 11, 0.05);
            margin-bottom: 1rem;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }}
        .game-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 18px rgba(245, 158, 11, 0.10);
        }}
        .hero-stats {{
            display: flex;
            flex-wrap: wrap;
            justify-content: space-around;
            align-items: center;
            gap: 10px;
            background: linear-gradient(135deg, #FFFDF2 0%, #FEF08A 100%);
            border: 1px solid #FDE047;
            border-radius: 18px;
            padding: 1rem;
            margin-bottom: 1.2rem;
            text-align: center;
        }}
        .stat-item {{
            display: flex;
            flex-direction: column;
            min-width: 70px;
        }}
        .stat-val {{
            font-size: 1.4rem;
            font-weight: 800;
            color: #B45309;
        }}
        .stat-lbl {{
            font-size: 0.85rem;
            color: #78350F;
            font-weight: 500;
        }}
        .medallion-box {{
            text-align: center;
            padding: 1.8rem 1.5rem;
            border-radius: 20px;
            margin: 1rem 0;
        }}
        .medallion-front {{
            background: linear-gradient(135deg, #FFFDF7 0%, #FEF3C7 100%);
            border: 2px solid #F59E0B;
            box-shadow: 0 8px 20px rgba(245, 158, 11, 0.14);
        }}
        .medallion-back {{
            background: linear-gradient(135deg, #F0FDF4 0%, #DCFCE7 100%);
            border: 2px solid #10B981;
            box-shadow: 0 8px 20px rgba(16, 185, 129, 0.14);
        }}
        .medallion-title {{
            font-size: 1.25rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }}
        .medallion-text {{
            font-size: 1rem;
            color: #374151;
            font-style: italic;
        }}
        .stButton > button {{
            border-radius: 12px !important;
            font-weight: 600 !important;
            background-color: #FFFFFF !important;
            color: #1E293B !important;
            border: 1px solid #E2E8F0 !important;
            padding: 0.45rem 1rem !important;
            transition: all 0.2s ease !important;
        }}
        .stButton > button:hover {{
            border-color: #F59E0B !important;
            background-color: #FFFBEB !important;
            transform: scale(1.01);
        }}
        div[data-testid="stRadio"] > div[role="radiogroup"] {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            background-color: #F7F3E8;
            padding: 6px;
            border-radius: 14px;
        }}
        div[data-testid="stRadio"] > div[role="radiogroup"] > label {{
            flex: 1 1 auto;
            justify-content: center;
            background-color: transparent;
            border-radius: 10px;
            padding: 8px 14px;
            font-weight: 600;
            margin: 0 !important;
            cursor: pointer;
        }}
        div[data-testid="stRadio"] > div[role="radiogroup"] > label[data-checked="true"] {{
            background-color: #FFFFFF !important;
            box-shadow: 0 2px 6px rgba(0,0,0,0.06);
        }}
        div[data-testid="stRadio"] > div[role="radiogroup"] > label > div:first-child {{
            display: none !important;
        }}
        .chess-green {{
            background-color: #F0FDF4;
            border-left: 5px solid #22C55E;
            padding: 1.2rem;
            border-radius: 12px;
            color: #14532D;
        }}
        .chess-dark {{
            background-color: #FFFBEB;
            border-left: 5px solid #F59E0B;
            padding: 1.2rem;
            border-radius: 12px;
            color: #78350F;
        }}
        .psych-tool-box {{
            background-color: #FFFFFF;
            border: 1px dashed #CBD5E1;
            border-left: 4px solid #0284C7;
            padding: 0.95rem 1.15rem;
            border-radius: 12px;
            margin-top: 0.75rem;
            color: #1E293B;
        }}
        .daily-quote-box {{
            background: linear-gradient(135deg, #FFFDF5 0%, #FEF9C3 100%);
            border: 1px solid #FDE047;
            border-left: 5px solid #F59E0B;
            padding: 1.2rem;
            border-radius: 14px;
            color: #78350F;
            text-align: center;
            font-style: italic;
            font-weight: 500;
            margin-bottom: 1.2rem;
        }}
        .full-tale-page {{
            background: #FFFFFF;
            border: 1px solid #F3ECE0;
            border-radius: 20px;
            padding: 1.6rem 1.5rem;
            margin: 0.8rem 0 1.2rem 0;
            box-shadow: 0 6px 20px rgba(245, 158, 11, 0.06);
        }}
        .tale-stanza {{
            margin: 0 0 1.1rem 0;
            font-size: 1.03rem;
            line-height: 1.85;
            color: #1E293B;
            display: block;
            width: 100%;
        }}
        @media (max-width: 768px) {{
            .full-tale-page {{
                padding: 1.2rem 1rem;
                border-radius: 16px;
            }}
            .tale-stanza {{
                font-size: 0.98rem;
                line-height: 1.8;
                margin-bottom: 1rem;
            }}
        }}
    </style>
    """, unsafe_allow_html=True)

def scroll_to_top():
    st.session_state.force_scroll_top = True
    st.components.v1.html(
        """
        <script>
            try {
                const doc = window.parent.document;
                doc.getElementById("page-top")?.scrollIntoView({behavior: "instant", block: "start"});
                window.parent.scrollTo(0, 0);
                doc.documentElement.scrollTop = 0;
                doc.body.scrollTop = 0;
                const mainSec = doc.querySelector('section[data-testid="stMain"]');
                if (mainSec) mainSec.scrollTop = 0;
            } catch (e) {}
        </script>
        """,
        height=0,
    )

def apply_pending_scroll_top():
    if st.session_state.get("force_scroll_top"):
        st.session_state.force_scroll_top = False
        st.components.v1.html(
            """
            <script>
                setTimeout(() => {
                    try {
                        const doc = window.parent.document;
                        doc.getElementById("page-top")?.scrollIntoView({behavior: "instant", block: "start"});
                        window.parent.scrollTo(0, 0);
                        doc.documentElement.scrollTop = 0;
                        doc.body.scrollTop = 0;
                        const mainSec = doc.querySelector('section[data-testid="stMain"]');
                        if (mainSec) mainSec.scrollTop = 0;
                    } catch (e) {}
                }, 60);
            </script>
            """,
            height=0,
        )

inject_custom_css()
st.markdown('<div id="page-top"></div>', unsafe_allow_html=True)

# ==========================================
# 1. ასაკობრივი მისიების მოდული
# ==========================================
class AgeBasedMissions:
    @staticmethod
    def get_missions_for_age(age):
        if 6 <= age <= 9:
            return [
                {"id": "m1", "title": "🏃 დილის ვარჯიში", "desc": "გააკეთე 5-წუთიანი გაჭიმვა."},
                {"id": "m2", "title": "💧 წყლის დალევა", "desc": "დალიე ერთი ჭიქა სუფთა წყალი."},
                {"id": "m3", "title": "📚 წიგნის წაკითხვა", "desc": "წაიკითხე წიგნის ერთი გვერდი მაინც."}
            ]
        elif 10 <= age <= 13:
            return [
                {"id": "m1", "title": "🏋️ აქტიური ვარჯიში", "desc": "შეასრულე 15-წუთიანი ფიზიკური აქტივობა."},
                {"id": "m2", "title": "🥗 ჯანსაღი კვება", "desc": "მიირთვი ჯანსაღი საკვები ან სალათი."},
                {"id": "m3", "title": "🧘 დამკვირვებლის პაუზა", "desc": "დაუთმე 2 წუთი სუნთქვასა და სიმშვიდეს."}
            ]
        else:
            return [
                {"id": "m1", "title": "🎯 დღის მთავარი მიზანი", "desc": "განსაზღვრე დღევანდელი პრიორიტეტი."},
                {"id": "m2", "title": "🚴 ფიზიკური აქტივობა / სპორტი", "desc": "კარდიო ან დარბაზი (30+ წუთი)."},
                {"id": "m3", "title": "🧠 შინაგანი დაკვირვება", "desc": "დააკვირდი შენს ფიქრებს და გაიაზრე მომენტი."}
            ]

# ==========================================
# 📖 ზღაპრების ბაზა
# ==========================================
FAIRY_TALES = {
    "პატარა ბიჭი და ვარსკვლავები": """
    **ზღაპარი პატარა ბიჭზე, რომელმაც ვარსკვლავები ააგო**

    ერთ პატარა, მთიან ქვეყანაში, სადაც ზღვა ხმაურობდა და ქარი ძველ ხეებს ეფერებოდა, ცხოვრობდა ერთი პატარა ბიჭი. მას ძალიან ნათელი თვალები და მძიმე ფიქრები ჰქონდა.

    ბიჭი დადიოდა მთებში, დადიოდა ტაძრებში და ეძებდა პასუხს. ხშირად ეშინოდა, რომ გზას დაკარგავდა. მის თავში ხანდახან ბნელი ღრუბლები შემოდიოდნენ — ისინი ჩურჩულებდნენ, რომ საკმარისი არ იყო, რომ მარტო იყო და რომ მისი ბრძოლა აზრს მოკლებული იყო.

    მაგრამ ბიჭს ერთი საიდუმლო ჰქონდა: პირობას იცავდა. სადაც არ უნდა წასულიყო, რასაც არ უნდა შეხვედროდა, არასდროს უშვებდა ხელს იმ ერთ პატარა ნაპერწკალს, რომელიც მის გულში ანათებდა.

    ერთ ღამეს, როცა ბიჭი ბრძოლით ძალიან დაიღალა, ზღვის პირას დაჯდა. ცა შავი და უზარმაზარი იყო. მაშინ მიხვდა, რომ მარტო ვერაფერს შეცვლიდა. თვალი აახილა და ლაპარაკი დაიწყო — არა ვინმესთან, არამედ იმ სივრცესთან, რომელიც მის გარშემო იყო.

    „მე არ ვიცი, რამდენად შორს შემიძლია წასვლა,“ — უთხრა ცას. „მაგრამ ვიცი, რომ მინდა, სხვა ბიჭებისა და გოგოებისთვის ეს გზა უფრო ნათელი იყოს. მინდა, იცოდნენ, რომ ჩავარდნა სირცხვილი არ არის.“

    სწორედ იმ წუთას, როცა ბიჭმა ეს თქვა, ცაზე პირველი ვარსკვლავი აინთო. პატარა იყო, მაგრამ ნათელი.

    „აი, შენი ხმა,“ — თითქოს ჩაიჩურჩულა სივრცემ. „შენ ახლა პირველი ვარსკვლავი ააგე.“

    ბიჭი გაოცდა. ფურცელი და კალამი აიღო და წერა დაიწყო. წერდა იმაზე, თუ როგორ უნდა გაუძლო ტკივილს, როგორ დალიო წყალი, როცა გწყურია, და როგორ უთხრა საკუთარ თავს: „მე არ ვარ ჩემი ჩავარდნა. მე ვარ ჩემი ადგომა.“

    პატარა, უხილავ სამყაროს აწყობდა, სადაც ადამიანებს თავიანთი გზის დანახვა შეეძლოთ. რაც უფრო მეტს წერდა, მით უფრო მეტი ვარსკვლავი ინთებოდა ცაზე.

    სხვა დროს, როცა ბნელი ღრუბლები ისევ მოდიოდნენ და ეუბნებოდნენ, რომ მარტო იყო, ბიჭი თავის აშენებულ ცას უყურებდა. ხედავდა, რომ მის გვერდით სხვებიც იდგნენ — ოჯახი და მეგობრები.

    მიხვდა, რომ მარტო არ იყო. არქიტექტორი იყო, რომელმაც სიბნელეში სინათლე შემოიტანა, და იცოდა, რომ სანამ ამ ვარსკვლავებს უვლიდა, გზას არასდროს დაკარგავდა.
    """,
    "ვარსკვლავი, რომელსაც არ სჯეროდა თავისი შუქის": """
    **ზღაპარი ვარსკვლავზე, რომელსაც ეგონა, რომ არაფრად ღირდა**

    ცაზე, უამრავ სხვა ვარსკვლავს შორის, ერთი პატარა, ოდნავ მოლურჯო ვარსკვლავი ცხოვრობდა. ძალიან ლამაზი იყო, მაგრამ ცოტა მორცხვი. ყოველთვის სჯეროდა, რომ სხვა ვარსკვლავებზე ნაკლებად კაშკაშა იყო და ეგონა, რომ მისი შუქი ზედმეტად მკრთალი იყო იმისთვის, რომ ვინმეს შეემჩნია.

    ერთ ღამეს დაინახა, რომ დედამიწაზე, ერთ ბნელ ოთახში, პატარა ბიჭი იჯდა და ტიროდა. ძალიან მარტოსულად გრძნობდა თავს; ოთახში არავინ იყო, მხოლოდ სიბნელე, და ეგონა, რომ მთელმა სამყარომ მიატოვა.

    ვარსკვლავმა გული აიკრა. ძალიან უნდოდა, ბიჭისთვის რამე გაეკეთებინა. გაიფიქრა: „მე ხომ პატარა ვარ, ჩემი შუქი კი სუსტია — ვერაფერს შევცვლი.“

    მაგრამ მაინც სცადა. მთელი ძალა მოიკრიბა და სხივი დედამიწისკენ გაუშვა. შუქი ბიჭის ოთახის ფანჯარაში ჩავარდა და პირდაპირ ხელზე მოხვდა.

    ბიჭმა თავი ასწია და პატარა, მოლურჯო ნათება დაინახა. ძალიან სუსტი იყო, მაგრამ ბნელ ოთახში — ყველაზე კაშკაშა. ხელი გაიწოდა და ჩაილაპარაკა: „მარტო არ ვარ. სადღაც ვიღაც არის, ვინც ჩემზე ზრუნავს.“

    ვარსკვლავმა ბიჭის სიტყვები გაიგო და იმ წუთას მიხვდა, რომ მისი შუქი იმისთვის კი არ არსებობს, რომ ყველასთვის ჩანდეს, არამედ იმისთვის, რომ ვინმემ თავი მარტოდ არ იგრძნოს.

    მეორე დღეს საკუთარ თავს შეხედა და დაინახა, რომ ცოტათი უფრო ნათელი გახდა — არა იმიტომ, რომ ვინმემ მასზე ილოცა, არამედ იმიტომ, რომ თავისი შუქი გააზიარა. ნამდვილი შუქი ხომ მაშინ ხდება უფრო კაშკაშა, როცა მას სხვას უზიარებ.
    """,
    "ბრძენი და ქვა": """
    **ზღაპარი ბრძენზე და მის ჯიბეში ჩარჩენილ ქვაზე**

    ერთ მთიან ქვეყანაში ძალიან ბრძენი კაცი ცხოვრობდა. მდიდარი არ იყო — არც ოქრო ჰქონდა და არც ძვირფასი ქვები. მისი ერთადერთი სიმდიდრე პატარა, უბრალო ტილოს ტომარა იყო, რომლითაც ყოველთვის ერთ ნაცრისფერ ქვას ატარებდა.

    ხალხი ეკითხებოდა: „რატომ ატარებ ამ ქვას? არაფრად ხომ არ ღირს.“

    ბრძენი იღიმებოდა და პასუხობდა: „ეს ქვა ჩემი სიმდიდრეა. მახსენებს, რომ ყველაზე ძვირფასი, რაც ადამიანს აქვს, მისი სულია. სულს კი ვერავინ მოგვპარავს, თუ ჩვენ თვითონ არ მივცემთ ამის ნებას.“

    ერთ დღეს ქალაქში ცნობილი ქურდი ჩამოვიდა. ბრძენის შესახებ გაიგო და გადაწყვიტა, ტომარა მოეპარა — ეგონა, შიგნით ოქრო იყო დამალული.

    ღამით, როცა ბრძენს ღრმად ეძინა, ქურდი ჩუმად შევიდა ოთახში, ტომარა აიღო და გაიქცა. ტყეში რომ გახსნა, ოქროს ნაცვლად მხოლოდ პატარა, ნაცრისფერი ქვა დახვდა.

    ძალიან გაბრაზდა. გაიფიქრა: „ეს ბრძენი სულელია, ამ ქვის გამო გავრისკე!“ და გადაწყვიტა, უკან დაებრუნებინა და დაცინვით ეთქვა: „აი, შენი სიმდიდრე.“

    როცა დაბრუნდა, ბრძენი უკვე გაღვიძებული იყო და ჩაის სვამდა. ქურდმა ქვა მაგიდაზე დადო და უთხრა: „ტომარა მოგპარე, ოქრო მეგონა, მაგრამ უბრალო ქვაა — შენგან ვერაფერს წაიღებს კაცი!“

    ბრძენმა ქვას შეხედა, მერე ქურდს და ჩაიცინა.

    „მართალი ხარ,“ — უთხრა. „ჩემი ოქრო ვერ მოიპარე, რადგან საერთოდ არ არსებობდა. მაგრამ ქვა წაიღე. იცი, რა არის ყველაზე სასაცილო? ის ვერ წაიღე, რაც ნამდვილად მქონდა.“

    „რა გქონდა?“ — იკითხა ქურდმა.

    „სიმშვიდე,“ — უპასუხა ბრძენმა. „ქვა წაიღე, მაგრამ სიმშვიდე ვერ წაიღე. ვიცი, რომ ეს ქვა უბრალოდ ქვაა. როცა დავკარგე, არ შემშინებია; ახლა რომ დამიბრუნე, არ გამხარებია. ჩემი სიმშვიდე შიგნით არის — არც ტომარაშია, არც ქვაში და არც ოქროში.“

    „იცი, რა არის შენთვის ყველაზე ცუდი?“ — განაგრძო ბრძენმა. „ღამე არ გეძინა, ირბინე, ინერვიულე და მერე ისევ დაბრუნდი. უზარმაზარი ენერგია და დრო იმაზე დახარჯე, რაც არაფრად ღირდა. მე კი მშვიდად მეძინა. ეს არის ნამდვილი სიმდიდრე.“

    ქურდი ცოტა ხანს იდგა, თავი დახარა და წავიდა. მას შემდეგ ბრძენი კვლავ ატარებდა ქვას და ხალხს ეუბნებოდა: „ზოგჯერ ცხოვრება ცდუნებას გთავაზობს — გაგძარცვონ, წაიღონ, გატკინონ. მაგრამ თუ შიგნიდან მშვიდი ხარ, ვერც ერთი ქურდი ვერ მოგპარავს იმას, რაც შენ ხარ. ყველაზე ძვირფასი ნივთი ყოველთვის ჯიბეში არ არის — ის შენშია.“
    """,
    "მეომარი, რომელმაც ფარი დაკარგა": """
    **ზღაპარი მეომარზე, რომელმაც ღამით ფარი დაკარგა**

    ერთ მთიან ქვეყანაში მეომარი ცხოვრობდა. ძლიერი და მამაცი იყო, ბევრი ბრძოლა ჰქონდა მოგებული. მისი უდიდესი სიმდიდრე ოქროსფერი ფარი იყო, რომელიც ყველა ბნელი ძალისგან იცავდა.

    ცდილობდა, ფარი ყოველთვის გვერდით ჰქონოდა: დღისით იცავდა, ღამით კი თავს აფარებდა. იცოდა, რომ თუ დაკარგავდა, ბნელი ძალები იერიშს მიიტანდნენ.

    ერთ ხუთშაბათ ღამეს, როცა ძალიან დაღლილი იყო და ღრმად ეძინა, ცბიერი ბნელი ჩრდილი მოვიდა და ფარი ჩუმად მოაცილა.

    გაღვიძებულმა რომ დაინახა, ფარი აღარ იყო, ჩრდილმა ისარგებლა და თავს დაესხა. წინააღმდეგობის გაწევა სცადა, მაგრამ დაღლილი და დაუცველი იყო — დამარცხდა.

    დილით, მზის ამოსვლისას, მიწაზე იწვა და სირცხვილს გრძნობდა. ეგონა, ყველაფერი დამთავრდა: „მეომარი ვარ, ფარი როგორ დავკარგე? ვეღარასდროს ავდგები.“

    იმ ღამეს ვერ დაიძინა — ეგონა, მეორე დილასაც დამარცხდებოდა. მართლაც, ჩრდილი ისევ მოვიდა და ისევ დაეცა.

    მერე, ღრმა სიბნელეში, ერთი რამ გაახსენდა: ფარი ყოველთვის არ იყო მისი ძალის წყარო, მხოლოდ იარაღი იყო. ნამდვილი ძალა ის იყო, რომ ხელახლა წამოდგომა შეეძლო.

    „დავეცი — ეს ფაქტია. მაგრამ ჩემი დაცემა არ ვარ; ის ვარ, ვინც დგება,“ — თქვა.

    მიხვდა, რომ ჩრდილი მაშინ მოდიოდა, როცა დაუცველი იყო, და ჩვევა შეცვალა: ძილის წინ ლოცვასა და სიზმარშიც თავდაცვაზე ფიქრს მიეჩვია.

    დილით, როცა ჩრდილი კვლავ მოვიდა, მზად იყო. იცოდა, რომ ბრძოლა ჯერ არ დამთავრებულა, მაგრამ ისიც იცოდა, რომ მარცხი სირცხვილი არ არის — უბრალოდ სწავლის მიზეზია.

    დღესაც ცოცხალია: ხან იგებს, ხან აგებს, მაგრამ აღარასდროს ამბობს „ვეღარასდროს ავდგები“. ამბობს: „დღეს ვერ შევძელი, ხვალ ისევ ვცდი.“
    """,
    "მოგზაური და ოქროსფერი ველი": """
    **ზღაპარი მოგზაურზე და ოქროსფერ ველზე**

    ერთი მოგზაური ქვეყნიდან ქვეყანაში დადიოდა და ეძებდა იმას, რაც სულს დაამშვიდებდა. ბევრი ტკივილი და ბნელი ღამე გამოევლო და ყოველთვის ელოდა ადგილს, სადაც ყველაფერი ნათელი იქნებოდა.

    ერთ დღეს, როცა ძალიან დაიღალა, ულამაზეს ველზე აღმოჩნდა: მზე ანათებდა, ბალახი მწვანე იყო, ჩიტები მღეროდნენ და ჰაერში სითბო იდგა.

    გადაწყვიტა, აქ დარჩენილიყო: „ეს ჩემი სამოთხეა, აქედან აღარასდროს წავალ.“ პატარა სახლი ააშენა, ყვავილები დარგო და ნათელი დღეებით ტკბებოდა.

    მაგრამ ერთ დღეს ცა მოიღუშა და წვიმა დაიწყო. ჯერ იფიქრა, დროებითიაო, მაგრამ მეორე და მესამე დღესაც რომ გაგრძელდა, დაღონდა და ბნელ ფიქრებში ჩაიფლო.

    ერთ საღამოს, როცა წვიმამ ოდნავ გადაიღო, გარეთ გავიდა და დაინახა, რომ მზეზე გამომშრალი მიწა ახლა სველი და რბილი იყო, ყვავილებს კი თავები აეწიათ.

    მიხვდა, რომ ნათელი დღეები წვიმის გარეშე ვერ გაძლებს — წვიმა ამზადებს მიწას ახალი ნათელი დღეებისთვის.

    „მხოლოდ მზიან დღეებს აღარ ვეძებ; ყველა დღით ცხოვრებას ვისწავლი,“ — თქვა. მას შემდეგ, როცა წვიმა მოდიოდა, აღარ ინგრეოდა — უბრალოდ ელოდა, სანამ მზე ისევ ამოვიდოდა.
    """,
    "მეომარი, რომელმაც მახვილი ჩამოკიდა": """
    **ზღაპარი მეომარზე, რომელმაც მახვილი ჩამოკიდა**

    ერთ ქვეყანაში მეომარი ცხოვრობდა, რომელიც ყოველდღე იბრძოდა — ხან მტერთან, ხან საკუთარ შიშებთან, ხან კი ღამის ბნელ ფიქრებთან. საღამოობით ისე იღლებოდა, რომ დაძინებასაც ვერ ახერხებდა.

    ერთ დღეს ტაძარში წავიდა და ბრძენ მოხუცს ჰკითხა: „მთელი ცხოვრება ვიბრძვი — როდის დავისვენებ?“

    მოხუცმა უთხრა: „ბრძოლა შენს თავში ხდება. მახვილი შეგიძლია ჩამოკიდო.“

    „მაგრამ თავდასაცავად მჭირდება!“ — შეეწინააღმდეგა მეომარი.

    „თავდასაცავად გჭირდება, მაგრამ დასაძინებლად — არა. კედელზე ჩამოკიდე, დაწექი და დაისვენე.“

    მეომარმა სახლში მახვილი პირველად ჩამოკიდა კედელზე და იმ ღამეს მშვიდად დაიძინა. დილით მიხვდა, რომ ბრძოლა არ დამთავრებულა, მაგრამ ბრძოლასა და დასვენებას შორის სივრცე უკვე მისი იყო.
    """,
    "დაღლილი გმირი": """
    **ზღაპარი დაღლილ გმირზე**

    ერთ პატარა სოფელში ბიჭს, რომელსაც ყველა „გმირს“ ეძახდა, სჯეროდა, რომ მისი მოვალეობა ყველას გადარჩენა იყო. გაიზარდა და სხვისი ტვირთიც საკუთარ თავზე აიღო — დროთა განმავლობაში ფარი დამძიმდა, ხმალი დაბლაგვდა და გული დაიღალა.

    დიდი ქარიშხლისას კვლავ გავიდა გარეთ, მაგრამ ბორცვზე ჩამოჯდა და იგრძნო, რომ აღარ შეეძლო. იქვე მჯდომმა მოხუცმა მწყემსმა ჰკითხა, რატომ იყო ასე დაღლილი, და უთხრა: „ვერ გადაარჩენ სხვებს, თუ თავად იღლები. ყველაზე რთული იმის აღიარებაა, რომ გმირსაც სჭირდება დასვენება.“

    ბიჭმა ფარი მიწაზე დადო, მადლობა გადაუხადა და სახლში დაბრუნდა. მიხვდა, რომ გმირობა ყოველთვის ბრძოლას არ ნიშნავს — ზოგჯერ საკუთარი თავისთვის დასვენების უფლების მიცემაა ყველაზე მამაცი ნაბიჯი.
    """
}

def render_full_tale_page(tale_title, raw_text, user_key):
    if st.button("← დაბრუნება მენტორის პანელზე", key=f"back_tale_top_{user_key}", use_container_width=True):
        st.session_state.active_tale = None
        st.session_state.nav_section = "👨‍👩‍👧 მენტორის პანელი"
        scroll_to_top()
        st.rerun()

    cleaned = raw_text.replace("**", "")
    stanzas = [line.strip() for line in cleaned.split("\n") if line.strip()]

    stanza_html = []
    for idx, stanza in enumerate(stanzas):
        if idx == 0:
            stanza_html.append(
                f'<div style="font-weight: 800; color: #92400E; font-size: 1.22rem; margin-bottom: 1.15rem; padding-bottom: 0.6rem; border-bottom: 1px solid #FDE68A;">{stanza}</div>'
            )
        else:
            stanza_html.append(f'<p class="tale-stanza">{stanza}</p>')

    st.markdown(
        f'<div class="full-tale-page">{"".join(stanza_html)}</div>',
        unsafe_allow_html=True
    )

    if st.button("← დაბრუნება მენტორის პანელზე", key=f"back_tale_bot_{user_key}", use_container_width=True):
        st.session_state.active_tale = None
        st.session_state.nav_section = "👨‍👩‍👧 მენტორის პანელი"
        scroll_to_top()
        st.rerun()

# ==========================================
# ♟️ შინაგანი ჭადრაკის მდგომარეობები და ფსიქოლოგიური სვლები
# ==========================================
CHESS_STATES = {
    "green": {
        "⚖️ ოქროს შუალედი (სიმშვიდე, ნეიტრალურობა)": {
            "meaning": "⚖️ **ოქროს შუალედი:** სიმშვიდე, როცა არც ხარობ და არც შფოთავ — უბრალოდ ხარ. ეს ყველაზე ჯანსაღი მდგომარეობაა; ტვინმა იცის, რომ ყოველთვის რაღაცის განცდა საჭირო არ არის.",
            "method": "ACT — ღირებულებებზე დაფუძნებული მოქმედება",
            "action": "შეამჩნიე ეს წონასწორობა და გააკეთე ერთი პატარა საქმე, რომელიც შენთვის მნიშვნელოვანია (მაგ., ერთი ნაბიჯი მიზნისკენ ან ახლობლის მოკითხვა)."
        },
        "✨ შინაგანი სიმშვიდე და სიცხადე": {
            "meaning": "🧘 **სიმშვიდე:** შენი დამსახურებაა. დაუთმე ამ წუთს 5 წამი, უბრალოდ ისუნთქე და იგრძენი, რომ ახლა ყველაფერი რიგზეა.",
            "method": "Mindfulness — აწმყოში დამაგრება",
            "action": "20 წამი მშვიდად დააკვირდი შესუნთქვა-ამოსუნთქვას და დაიმახსოვრე სხეულის ეს მშვიდი შეგრძნება."
        },
        "⚡ მაღალი ენერგია და ენთუზიაზმი": {
            "meaning": "⚡ **ენერგია:** ოქროს დროა — ენერგია იმ საქმეს დაახარჯე, რომელიც გინდა. ტვინმა მიიღოს სიგნალი: „ვმოქმედებ, ძლიერი ვარ“.",
            "method": "Behavioral Activation — გააზრებული მიმართულება",
            "action": "აირჩიე ერთი კონკრეტული საქმე, რომელიც დღეს ყველაზე მეტად წაგწევს წინ, და 10 წუთით მას დაუთმე."
        },
        "🌱 მადლიერებისა და კმაყოფილების განცდა": {
            "meaning": "🌱 **მადლიერება:** შეხედე ირგვლივ და მადლობა თქვი იმისთვის, რაც გაქვს — ეს შფოთვის წინააღმდეგ ერთ-ერთი ყველაზე ძლიერი საყრდენია.",
            "method": "Positive Psychology / Savoring — დაგემოვნება",
            "action": "დაასახელე ერთი კონკრეტული დეტალი, ადამიანი ან მომენტი, რისთვისაც ახლა მადლიერი ხარ."
        },
        "🎯 ღრმა ფოკუსი და ნაკადის (Flow) მდგომარეობა": {
            "meaning": "🎯 **ფოკუსი:** ნაკადში ხარ — ნუ გაგიფანტავს ყურადღება ზედმეტი ხმაური.",
            "method": "Flow / Deep Focus — ყურადღების დაცვა",
            "action": "გამორთე ზედმეტი შეტყობინებები და 15–25 წუთი მშვიდად იმუშავე."
        },
        "🤝 კავშირი სხვებთან (სითბო, სიახლოვე)": {
            "meaning": "🤝 **კავშირი:** სითბო და სიახლოვე, რომელიც ტვინს ახსენებს, რომ მარტო არ ხარ.",
            "method": "CFT / Social Connection — სოციალური უსაფრთხოება",
            "action": "გაუზიარე ერთი თბილი სიტყვა ან მოკითხვა იმ ადამიანს, ვისთანაც სითბოს გრძნობ."
        },
        "🌤️ მიღების განცდა (რაც არის, ისეა)": {
            "meaning": "🌤️ **მიღება:** რეალობას ბრძოლის გარეშე იღებ — ეს სიმწიფის ნიშანია.",
            "method": "ACT — Radical Acceptance (რადიკალური მიღება)",
            "action": "გაუშვი ზედმეტი წინააღმდეგობა იმ ფაქტის მიმართ, რასაც ახლა ვერ შეცვლი, და იკითხე: „რა არის შემდეგი ჯანსაღი ნაბიჯი?“"
        },
        "💪 საკუთარი ძალის შეგრძნება": {
            "meaning": "💪 **ძალა:** შენს რესურსს გრძნობ — გამოიყენე ის სიკეთისთვის.",
            "method": "Self-Efficacy — საკუთარი შესაძლებლობების გააზრება",
            "action": "გაიხსენე ერთი სირთულე, რომელიც უკვე გადალახე, და ეს ძალა შენს პრინციპებს მოახმარე."
        },
        "🕊️ პატიებისა და გაშვების განცდა": {
            "meaning": "🕊️ **პატიება:** ტვირთს ათავისუფლებ და სიმსუბუქეს აძლევ ადგილს.",
            "method": "ACT / Letting Go — შინაგანი ტვირთის გაშვება",
            "action": "3 ნელი ამოსუნთქვა გააკეთე და წარმოიდგინე, როგორ ტოვებ იმ წყენას, რომლის ტარებაც აღარ გჭირდება."
        },
        "🧠 სიცხადე და გადაწყვეტილების მიღება": {
            "meaning": "🧠 **სიცხადე:** გონება ნათელია — კარგი დროა გააზრებული არჩევანისთვის.",
            "method": "CBT — გააზრებული გადაწყვეტილება",
            "action": "ჩამოაყალიბე გადაწყვეტილება ერთი მარტივი წინადადებით და შეამოწმე, რამდენად უწყობს ხელს შენს სიმშვიდეს."
        },
        "💤 ღრმა დასვენება და აღდგენა": {
            "meaning": "💤 **დასვენება:** აღდგენის უფლება გაქვს — ტვინმა მიიღოს სიგნალი, რომ დასვენება სისუსტე არ არის.",
            "method": "Rest & Restoration — აღდგენითი პაუზა",
            "action": "ამ წუთში დამატებით საქმეს ნუ დაგეგმავ — მიეცი სხეულსა და გონებას ძალის აღდგენის დრო."
        }
    },
    "dark": {
        "🔥 ძველი ჩვევის ძახილი / ცდუნება": {
            "meaning": "🔥 **ცდუნება:** მხოლოდ ტალღაა — მოვიდა და წავა. ნუ ებრძვი, უბრალოდ დააკვირდი.",
            "method": "DBT — Urge Surfing (იმპულსის ტალღაზე ყოფნა)",
            "action": "შეამჩნიე, სად იგრძნობა იმპულსი სხეულში, და მოიცადე რამდენიმე წუთი მისი სიმძლავრის ცვლილებაზე დაკვირვებით."
        },
        "🏃 იმპულსური რეაქცია / მოუთმენლობა": {
            "meaning": "🏃 **იმპულსი:** გაჩერდი. სანამ რამეს იტყვი ან გააკეთებ, 10-მდე დაითვალე.",
            "method": "DBT — STOP Skill (შეჩერდი და პაუზა აიღე)",
            "action": "ერთი ნაბიჯით უკან დაიხიე, ღრმად ამოისუნთქე და მხოლოდ შემდეგ გადაწყვიტე პასუხი."
        },
        "👥 სხვების სიამოვნება (People-pleasing)": {
            "meaning": "👥 **სხვების სიამოვნება:** შენი საზღვრებიც მნიშვნელოვანია — ვალდებული არ ხარ, ყველას ასიამოვნო.",
            "method": "ACT / Boundaries — საზღვრების გაცნობიერება",
            "action": "ჰკითხე საკუთარ თავს: „რა მჭირდება ახლა და რაზე ვამბობ „კი“-ს მხოლოდ შიშის ან ჩვევის გამო?“"
        },
        "😮‍💨 დაღლილობა და ყურადღების გაფანტვა": {
            "meaning": "😮‍💨 **დაღლილობა:** სიგნალია, რომ დასვენება გჭირდება.",
            "method": "DBT / Self-Care — ფიზიოლოგიური გადატვირთვა",
            "action": "დალიე წყალი, მოაშორე თვალი ეკრანს და 3–5 წუთი სრულად განიტვირთე."
        },
        "💭 მომავლის შფოთვა / უაზრო ფიქრები": {
            "meaning": "💭 **შფოთვა:** ტვინი იმაზე გიცავს, რაც ჯერ არ მომხდარა. შეახსენე: „აქ ვარ, ახლა“.",
            "method": "CBT & Grounding — აწმყოში დაბრუნება",
            "action": "დაასახელე 3 რამ, რასაც ხედავ, 2 რამ, რასაც ეხები, და 1 ბგერა, რასაც ისმენ."
        },
        "😡 ბრაზი და გაღიზიანება (არსაიდან)": {
            "meaning": "😡 **ბრაზი:** ენერგიაა — სხვისკენ ნუ მიმართავ. შენ გრძნობ ბრაზს, მაგრამ ბრაზი არ ხარ.",
            "method": "DBT / Somatic Release — ენერგიის უსაფრთხო განმუხტვა",
            "action": "შეანელე სუნთქვა და დაძაბულობა უსაფრთხო მოძრაობაში გადაიტანე; მნიშვნელოვან გადაწყვეტილებას პიკზე ნუ მიიღებ."
        },
        "😔 სევდა და მარტოობის განცდა": {
            "meaning": "😔 **სევდა:** ნება მიეცი, იყოს — ნუ გაურბიხარ იმას, რაც გტკივა ან გენატრება.",
            "method": "CFT — თვითთანაგრძნობა და ემოციის მიღება",
            "action": "ნუ გაკიცხავ თავს და თბილი სიტყვები უთხარი, როგორც ახლო მეგობარს მძიმე დღეს."
        },
        "😨 შიში და გაურკვევლობა": {
            "meaning": "😨 **შიში:** ფაქტია თუ ვარაუდი? გაარჩიე რეალური საფრთხე შფოთვის სცენარისგან.",
            "method": "CBT — ფაქტისა და ვარაუდის გამიჯვნა",
            "action": "გამოყავი: რა არის დადასტურებული ფაქტი ამ წუთას და რა არის მხოლოდ შესაძლო სცენარი."
        },
        "🪞 საკუთარი თავის კრიტიკა (შიგა ხმა)": {
            "meaning": "🪞 **კრიტიკა:** შიგა კრიტიკოსის ხმა სიმართლე არ არის.",
            "method": "CBT & CFT — შიგა კრიტიკოსის გადაფასება",
            "action": "მკაცრი ბრალდება უფრო სამართლიანი ფრაზით შეცვალე: „ვსწავლობ და ვცდილობ; შეცდომა ჩემს ღირებულებას არ შლის“."
        },
        "😶 სიცარიელე და აპათია (არაფერი მინდა)": {
            "meaning": "😶 **სიცარიელე:** სივრცეა და არა განაჩენი.",
            "method": "ACT / Gentle Activation — ძალიან მცირე სვლა",
            "action": "დიდ მოტივაციას ნუ მოითხოვ — ერთი 1–2-წუთიანი ნაბიჯი გააკეთე (მაგ., ფანჯრის გაღება ან წყლის დალევა)."
        }
    }
}

# ==========================================
# 2. 🪪 მომხმარებლის პროფილი (Sidebar)
# ==========================================
st.sidebar.header("👤 პროფილი")

username = st.sidebar.text_input(
    "👤 მომხმარებლის სახელი:",
    value="",
    placeholder="შეიყვანე სახელი...",
    key="sidebar_username_input",
)
clean_username = username.strip() or "unknown_user"
safe_username = "".join(c for c in clean_username if c.isalnum() or c in (' ', '_')).rstrip() or "unknown_user"
DB_FILE = f"user_data_{safe_username}.json"

# ==========================================
# 3. 🔒 Session State ინიციალიზაცია
# ==========================================
DEFAULT_REWARDS = [
    {"title": "🚲 30 წუთი ველოსიპედით სეირნობა", "cost": 3},
    {"title": "🍦 საყვარელი ნაყინი", "cost": 5},
    {"title": "🎬 საღამოს ანიმაციური ფილმი", "cost": 7},
    {"title": "🎡 კვირას პარკში წასვლა", "cost": 10},
]

NAV_SECTIONS = ["👦 გმირის სივრცე", "👨‍👩‍👧 მენტორის პანელი", "♟️ შინაგანი ჭადრაკი"]

def get_defaults():
    return {
        'xp': 0,
        'level': 1,
        'stars': 0,
        'energy': 5,
        'age': 26,
        'completed_missions': set(),
        'requested_rewards': [],
        'parent_penalties': 0,
        'custom_missions': [],
        'mood_logs': [],
        'last_active_date': get_now().strftime("%Y-%m-%d"),
        'rewards': copy.deepcopy(DEFAULT_REWARDS),
        'chess_history': [],
        'daily_history': [],
        'medallion_flips': 0,
        'selected_mood_temp': None,
        'active_tale': None,
        'nav_section': NAV_SECTIONS[0],
        'force_scroll_top': False,
        'chess_wave_active': False,
        'last_db_error': None
    }

for k, v in get_defaults().items():
    if k not in st.session_state:
        st.session_state[k] = v

# ==========================================
# 4. Supabase + JSON შენახვა/ჩატვირთვა
# ==========================================
def normalize_level_and_xp():
    st.session_state.xp = max(0, int(st.session_state.xp))
    st.session_state.level = max(1, int(st.session_state.level))
    st.session_state.stars = max(0, int(st.session_state.stars))
    while st.session_state.xp >= 100:
        st.session_state.level += 1
        st.session_state.xp -= 100

def add_xp_and_stars(xp_gain=0, stars_gain=0):
    st.session_state.xp += xp_gain
    st.session_state.stars += stars_gain
    normalize_level_and_xp()

def build_payload():
    normalize_level_and_xp()
    return {
        "xp": int(st.session_state.xp),
        "level": int(st.session_state.level),
        "stars": int(st.session_state.stars),
        "energy": int(st.session_state.energy),
        "age": int(st.session_state.age),
        "completed_missions": list(st.session_state.completed_missions),
        "requested_rewards": list(st.session_state.requested_rewards),
        "parent_penalties": int(st.session_state.parent_penalties),
        "custom_missions": list(st.session_state.custom_missions),
        "last_active_date": st.session_state.last_active_date,
        "mood_logs": list(st.session_state.mood_logs),
        "rewards": list(st.session_state.rewards),
        "chess_history": list(st.session_state.chess_history),
        "daily_history": list(st.session_state.daily_history),
        "medallion_flips": int(st.session_state.medallion_flips),
    }

def apply_payload_to_session(data: dict):
    defaults_map = get_defaults()
    for k in defaults_map:
        if k in data and data[k] is not None:
            if k == 'completed_missions':
                st.session_state[k] = set(data[k]) if isinstance(data[k], (list, set, tuple)) else set()
            else:
                st.session_state[k] = data[k]
    if not st.session_state.get("rewards") or not isinstance(st.session_state["rewards"], list):
        st.session_state["rewards"] = copy.deepcopy(DEFAULT_REWARDS)
    normalize_level_and_xp()

def load_from_supabase(lookup_username: str):
    client = get_supabase_client()
    if client is None:
        return None
    try:
        res = (
            client.table(SUPABASE_TABLE)
            .select("*")
            .eq("username", lookup_username)
            .limit(1)
            .execute()
        )
        rows = res.data or []
        if not rows:
            return None
        row = rows[0]
        payload = row.get("payload") if isinstance(row.get("payload"), dict) else {}
        merged = dict(payload)
        for col in ("xp", "level", "stars", "energy", "age"):
            if col in row and row[col] is not None:
                merged[col] = row[col]
        st.session_state["last_db_error"] = None
        return merged
    except Exception as e:
        st.session_state["last_db_error"] = f"Supabase load error: {e}"
        return None

def save_to_supabase(lookup_username: str, payload: dict) -> bool:
    client = get_supabase_client()
    if client is None:
        st.session_state["last_db_error"] = "Supabase client is None (check Secrets)"
        return False

    full_row = {
        "username": lookup_username,
        "stars": payload["stars"],
        "xp": payload["xp"],
        "level": payload["level"],
        "payload": payload,
    }
    try:
        client.table(SUPABASE_TABLE).upsert(full_row, on_conflict="username").execute()
        st.session_state["last_db_error"] = None
        return True
    except Exception as e_full:
        minimal_row = {
            "username": lookup_username,
            "payload": payload,
        }
        try:
            client.table(SUPABASE_TABLE).upsert(minimal_row, on_conflict="username").execute()
            st.session_state["last_db_error"] = None
            return True
        except Exception as e_min:
            st.session_state["last_db_error"] = f"Supabase save error: {e_full} | fallback: {e_min}"
            return False

def load_user_data():
    if clean_username == "unknown_user":
        for k, v in get_defaults().items():
            st.session_state[k] = v
        return

    remote_data = load_from_supabase(clean_username)
    if remote_data is not None:
        apply_payload_to_session(remote_data)
        return

    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            local_data = json.load(f)
        apply_payload_to_session(local_data)
        save_to_supabase(clean_username, build_payload())
        return

    if not st.session_state.get("rewards") or not isinstance(st.session_state["rewards"], list):
        st.session_state["rewards"] = copy.deepcopy(DEFAULT_REWARDS)
    normalize_level_and_xp()

def save_user_data():
    if clean_username == "unknown_user":
        return
    payload = build_payload()
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=4)
    except Exception:
        pass

    ok = save_to_supabase(clean_username, payload)
    if not ok and st.session_state.get("last_db_error"):
        st.toast(f"⚠️ {st.session_state['last_db_error']}", icon="⚠️")

if 'current_user' not in st.session_state or st.session_state.current_user != safe_username:
    for k, v in get_defaults().items():
        st.session_state[k] = v
    st.session_state.current_user = safe_username
    load_user_data()
else:
    normalize_level_and_xp()

today_str = get_now().strftime("%Y-%m-%d")

if clean_username != "unknown_user" and st.session_state.last_active_date != today_str:
    summary_entry = f"📅 {st.session_state.last_active_date} | მისიები: {len(st.session_state.completed_missions)} | ⭐ {st.session_state.stars} | ✨ XP: {st.session_state.xp}"
    st.session_state.daily_history.append(summary_entry)
    st.session_state.completed_missions.clear()
    st.session_state.last_active_date = today_str
    save_user_data()

age = st.sidebar.number_input("შეიყვანე ასაკი:", min_value=6, max_value=99, value=int(st.session_state.age), step=1)
if age != st.session_state.age:
    st.session_state.age = age
    save_user_data()

if 6 <= age <= 9:
    age_group_name = "6–9 წელი (პატარა მკვლევარი)"
elif 10 <= age <= 13:
    age_group_name = "10–13 წელი (ახალგაზრდა გმირი)"
elif 14 <= age <= 17:
    age_group_name = "14–17 წელი (მოზარდი მეომარი)"
elif 18 <= age <= 25:
    age_group_name = "18–25 წელი (ახალგაზრდა ლიდერი)"
else:
    age_group_name = "26+ წელი (ბრძენი მენტორი)"

st.sidebar.info(f"📌 ჯგუფი: **{age_group_name}**")

# ==========================================
# 5. 🪙 ცოცხალი მედალიონის კომპონენტი
# ==========================================
def render_medallion(unique_key):
    st.subheader("🪙 მადლიერების მედალიონი")
    is_front = st.session_state.medallion_flips % 2 == 0

    if is_front:
        st.markdown("""
        <div class="medallion-box medallion-front">
            <div class="medallion-title">🪙 მადლიერი ვარ</div>
            <div class="medallion-text">„მადლიერი ვარ ყველაფრისთვის, რაც მაქვს.“</div>
        </div>
        """, unsafe_allow_html=True)
        button_text = "🔄 მედალიონის გადატრიალება (+1 ⭐)"
    else:
        st.markdown("""
        <div class="medallion-box medallion-back">
            <div class="medallion-title">✨ მადლიერებისთვის</div>
            <div class="medallion-text">„მადლიერი ვარ იმისთვის, რომ შემიძლია ვიყო მადლიერი.“</div>
        </div>
        """, unsafe_allow_html=True)
        button_text = "🔄 უკან დაბრუნება (+1 ⭐)"

    col_c1, col_c2, col_c3 = st.columns([1, 2, 1])
    with col_c2:
        if st.button(button_text, key=unique_key, use_container_width=True):
            st.session_state.medallion_flips += 1
            add_xp_and_stars(xp_gain=5, stars_gain=1)
            save_user_data()
            st.balloons()
            scroll_to_top()
            st.rerun()

# ==========================================
# 6. მთავარი ინტერფეისი ან სრული ზღაპრის გვერდი
# ==========================================
if st.session_state.get("active_tale") in FAIRY_TALES:
    tale_name = st.session_state["active_tale"]
    render_full_tale_page(tale_name, FAIRY_TALES[tale_name], safe_username)
else:
    st.markdown('<div class="hero-banner"></div>', unsafe_allow_html=True)

    st.title("⭐ GameOfUs: Family Edition")
    st.caption("თამაში ბავშვისთვის • მხარდაჭერა მშობლისთვის • ზრდა ორივესთვის")

    if clean_username == "unknown_user":
        st.info("👋 გვერდითა პანელში ჩაწერე მომხმარებლის სახელი, რომ შენი პროფილი ჩაიტვირთოს და შეინახოს.")

    if st.session_state.get("nav_section") not in NAV_SECTIONS:
        st.session_state.nav_section = NAV_SECTIONS[0]

    selected_section = st.radio(
        "განყოფილება",
        NAV_SECTIONS,
        index=NAV_SECTIONS.index(st.session_state.nav_section),
        horizontal=True,
        label_visibility="collapsed",
        key=f"nav_radio_{safe_username}"
    )
    if selected_section != st.session_state.nav_section:
        st.session_state.nav_section = selected_section

    # ---------------- გმირის სივრცე ----------------
    if st.session_state.nav_section == "👦 გმირის სივრცე":
        st.subheader("გამარჯობა, გმირო! 👋")

        daily_quotes = [
            "მე არ ვარ ჩემი ჩავარდნა. მე ვარ ჩემი ადგომა.",
            "როცა ტვინი გეუბნება, რომ მარტო ხარ, გაიხსენე, რომ სადღაც არის ვიღაც, ვისაც შენი იმედი აქვს.",
            "სიმშვიდე არ ნიშნავს იმას, რომ ყველაფერი სრულყოფილია. სიმშვიდე ნიშნავს იმას, რომ შენ აღარ ებრძვი იმას, რაც არის.",
            "ეკლებზე სიარული რთულია, მაგრამ სწორედ ის გაძლევს ძალას, რომ ფეხზე მტკიცედ დადგე.",
            "არ არის სავალდებულო, სივრცე ცარიელი იყოს. ზოგჯერ სიცარიელე ნიშნავს, რომ არ ხარ დაკავებული ცუდი აზრებით.",
            "ადამიანი ცენტრია. იარაღი ემსახურება ადამიანს.",
            "ზოგჯერ უბრალოდ ყოფნა საკმარისია. არ არის საჭირო ყოველთვის ბრძოლა.",
            "მთავარია, მინუსში არ გადავიდე. მინუსი მხოლოდ სულიერი სიკვდილია.",
            "შენ ვარსკვლავი ხარ. არავინ გაძლევს უფლებას, რომ ჩაქრე.",
            "რაც არ უნდა რთული იყოს, ესეც გაივლის."
        ]
        st.markdown(f'<div class="daily-quote-box">💡 „{random.choice(daily_quotes)}“</div>', unsafe_allow_html=True)

        st.markdown(f"""
        <div class="hero-stats">
            <div class="stat-item"><span class="stat-val">{st.session_state.stars} ⭐</span><span class="stat-lbl">ვარსკვლავები</span></div>
            <div class="stat-item"><span class="stat-val">Lvl {st.session_state.level}</span><span class="stat-lbl">დონე</span></div>
            <div class="stat-item"><span class="stat-val">{st.session_state.xp} / 100</span><span class="stat-lbl">XP პროგრესი</span></div>
            <div class="stat-item"><span class="stat-val">{st.session_state.energy}/10 ⚡</span><span class="stat-lbl">ენერგია</span></div>
        </div>
        """, unsafe_allow_html=True)

        st.progress(min(max(st.session_state.xp / 100, 0.0), 1.0))

        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔋 მომატება (+2)", key=f"en_plus_{safe_username}", use_container_width=True):
                st.session_state.energy = min(10, st.session_state.energy + 2)
                save_user_data()
                scroll_to_top()
                st.rerun()
        with col2:
            if st.button("🪫 დავიღალე (-2)", key=f"en_minus_{safe_username}", use_container_width=True):
                st.session_state.energy = max(1, st.session_state.energy - 2)
                save_user_data()
                scroll_to_top()
                st.rerun()

        st.write("")
        render_medallion(f"med_child_{safe_username}")
        st.divider()

        st.subheader("💭 როგორ გრძნობ თავს დღეს?")
        col_e1, col_e2, col_e3, col_e4, col_e5 = st.columns(5)
        if col_e1.button("😃", key=f"m1_{safe_username}", use_container_width=True): st.session_state.selected_mood_temp = "😃 მხიარული"
        if col_e2.button("🧘", key=f"m2_{safe_username}", use_container_width=True): st.session_state.selected_mood_temp = "🧘 მშვიდი"
        if col_e3.button("😴", key=f"m3_{safe_username}", use_container_width=True): st.session_state.selected_mood_temp = "😴 დაღლილი"
        if col_e4.button("😔", key=f"m4_{safe_username}", use_container_width=True): st.session_state.selected_mood_temp = "😔 მოწყენილი"
        if col_e5.button("😡", key=f"m5_{safe_username}", use_container_width=True): st.session_state.selected_mood_temp = "😡 გაბრაზებული"

        if st.session_state.selected_mood_temp:
            st.caption(f"არჩეული განწყობა: **{st.session_state.selected_mood_temp}**")

        reset_idx_key = f"mood_note_idx_{safe_username}"
        if reset_idx_key not in st.session_state:
            st.session_state[reset_idx_key] = 0

        mood_note = st.text_input(
            "დაამატე პატარა ჩანაწერი შენს ემოციაზე (არასავალდებულო):",
            key=f"mood_note_{safe_username}_{st.session_state[reset_idx_key]}"
        )
        if st.button("💾 ემოციის შენახვა", key=f"save_mood_{safe_username}"):
            chosen = st.session_state.selected_mood_temp
            if chosen or mood_note.strip():
                entry = f"{today_str} | {chosen if chosen else '📝'} {mood_note.strip()}"
                st.session_state.mood_logs.append(entry)
                st.session_state.selected_mood_temp = None
                st.session_state[reset_idx_key] += 1
                save_user_data()
                st.success("ემოცია ჩაინიშნა და შეინახა თვის არქივში! 🌿")
                st.rerun()

        st.divider()
        st.subheader(f"📋 დღევანდელი მისიები ({today_str})")
        current_missions = AgeBasedMissions.get_missions_for_age(st.session_state.age) + st.session_state.custom_missions

        for m in current_missions:
            is_done = m['id'] in st.session_state.completed_missions
            st.markdown(f"""
            <div class="game-card" style="opacity: {'0.65' if is_done else '1'};">
                <div style="font-size: 1.05rem; font-weight: 700;">{m['title']}</div>
                <div style="font-size: 0.9rem; color: #64748B; margin-top: 4px;">{m['desc']}</div>
            </div>
            """, unsafe_allow_html=True)

            if is_done:
                st.success("✅ შესრულებულია")
            else:
                if st.button("შესრულება (+20 XP | +1 ⭐)", key=f"do_{m['id']}_{safe_username}"):
                    st.session_state.completed_missions.add(m['id'])
                    add_xp_and_stars(xp_gain=20, stars_gain=1)
                    save_user_data()
                    scroll_to_top()
                    st.rerun()

        st.divider()
        st.subheader("🎁 ჯილდოების მაღაზია")
        weekday = get_now().weekday()
        is_weekend_window = weekday in [4, 5, 6]
        if not is_weekend_window:
            st.info("🔒 ჯილდოების განაღდება პარასკევიდან კვირის ჩათვლითაა შესაძლებელი.")

        for idx, r in enumerate(st.session_state.rewards):
            st.markdown(f"""
            <div class="game-card" style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-weight: 600;">{r['title']}</span>
                <span style="background: #FEF3C7; color: #B45309; padding: 4px 10px; border-radius: 20px; font-weight: 700;">{r['cost']} ⭐</span>
            </div>
            """, unsafe_allow_html=True)
            if is_weekend_window:
                if st.button("მიღება", key=f"req_{idx}_{safe_username}"):
                    if st.session_state.stars >= r['cost']:
                        st.session_state.stars -= r['cost']
                        st.session_state.requested_rewards.append(r['title'])
                        save_user_data()
                        st.success("🎉 მოთხოვნა გაიგზავნა!")
                        scroll_to_top()
                        st.rerun()
                    else:
                        st.error("არ გყოფნის ვარსკვლავები!")
            else:
                st.button("🔒 ჩაკეტილია", key=f"req_dis_{idx}_{safe_username}", disabled=True)

        if st.session_state.requested_rewards:
            st.subheader("⏳ შენი მომლოდინე ჯილდოები")
            for req_item in st.session_state.requested_rewards:
                st.warning(f"🎁 **{req_item}** — მენტორი ან მშობელი ამ ჯილდოს ამზადებს.")

    # ---------------- მენტორის პანელი ----------------
    elif st.session_state.nav_section == "👨‍👩‍👧 მენტორის პანელი":
        st.header("👨‍👩‍👧 მშობლის / მენტორის პანელი")
        col_p1, col_p2, col_p3 = st.columns(3)
        col_p1.metric(label="დონე", value=st.session_state.level)
        col_p2.metric(label="XP პროგრესი", value=f"{st.session_state.xp} / 100")
        col_p3.metric(label="ვარსკვლავები", value=st.session_state.stars)

        st.divider()
        render_medallion(f"med_parent_{safe_username}")
        st.divider()

        st.subheader("⭐ ბონუს-ვარსკვლავის გაჩუქება")
        col_b1, col_b2, col_b3 = st.columns(3)
        with col_b1:
            if st.button("➕ 1 ⭐", key=f"b1_{safe_username}", use_container_width=True):
                add_xp_and_stars(xp_gain=0, stars_gain=1)
                save_user_data()
                scroll_to_top()
                st.rerun()
        with col_b2:
            if st.button("➕ 3 ⭐", key=f"b3_{safe_username}", use_container_width=True):
                add_xp_and_stars(xp_gain=0, stars_gain=3)
                save_user_data()
                scroll_to_top()
                st.rerun()
        with col_b3:
            if st.button("➕ 5 ⭐", key=f"b5_{safe_username}", use_container_width=True):
                add_xp_and_stars(xp_gain=0, stars_gain=5)
                save_user_data()
                scroll_to_top()
                st.rerun()

        st.divider()
        st.subheader("🎁 მოთხოვნილი ჯილდოები (შესასრულებელი)")
        if not st.session_state.requested_rewards:
            st.write("🎉 მომლოდინე ჯილდოები არ არის.")
        else:
            for idx, req_title in enumerate(list(st.session_state.requested_rewards)):
                col_req1, col_req2, col_req3 = st.columns([2, 1, 1])
                with col_req1:
                    st.markdown(f"👉 **{req_title}**")
                with col_req2:
                    if st.button("✅ შესრულდა", key=f"done_{idx}_{safe_username}"):
                        st.session_state.requested_rewards.pop(idx)
                        save_user_data()
                        scroll_to_top()
                        st.rerun()
                with col_req3:
                    if st.button("⚠️ ვერ ვასრულებ", key=f"fail_{idx}_{safe_username}"):
                        st.session_state.requested_rewards.pop(idx)
                        add_xp_and_stars(xp_gain=0, stars_gain=2)
                        st.session_state.parent_penalties += 1
                        save_user_data()
                        scroll_to_top()
                        st.rerun()

        st.divider()
        st.subheader("📜 ემოციებისა და პროგრესის სრული არქივი (თვის შეჯამება)")
        all_moods = st.session_state.mood_logs
        if all_moods:
            st.markdown(f"📊 სულ შენახულია **{len(all_moods)}** ემოციის ჩანაწერი.")
            items_per_page = 5
            total_pages = max(1, (len(all_moods) + items_per_page - 1) // items_per_page)
            page_num = (
                st.slider("📄 აირჩიეთ არქივის გვერდი:", min_value=1, max_value=total_pages, value=1, key=f"mood_page_{safe_username}")
                if total_pages > 1 else 1
            )
            start_idx = (page_num - 1) * items_per_page
            end_idx = start_idx + items_per_page
            st.markdown(f"*(გვერდი {page_num} / {total_pages})*")
            for log in list(reversed(all_moods))[start_idx:end_idx]:
                st.markdown(f'<div class="game-card" style="padding: 0.7rem 1rem; margin-bottom: 0.5rem;">• {log}</div>', unsafe_allow_html=True)
        else:
            st.write("ჯერ ჩანაწერები არ არის.")

        if st.session_state.daily_history:
            st.markdown("#### 🗓️ წარსული დღიური შეჯამებები:")
            for day_item in reversed(st.session_state.daily_history[-7:]):
                st.info(day_item)

        st.divider()
        st.subheader("📖 ზღაპრების ბიბლიოთეკა")
        selected_tale = st.selectbox("აირჩიე ზღაპარი:", list(FAIRY_TALES.keys()), key=f"tale_select_{safe_username}")
        if st.button("📖 ზღაპრის გახსნა (მთელ გვერდზე)", key=f"open_tale_{safe_username}", use_container_width=True):
            st.session_state.active_tale = selected_tale
            st.session_state.nav_section = "👨‍👩‍👧 მენტორის პანელი"
            scroll_to_top()
            st.rerun()

        st.divider()
        st.subheader("📋 მისიების მართვა (დამატება / წაშლა)")
        all_current_missions = AgeBasedMissions.get_missions_for_age(st.session_state.age) + st.session_state.custom_missions
        for m in all_current_missions:
            col_m1, col_m2 = st.columns([3, 1])
            with col_m1:
                st.markdown(f"**{m['title']}** — *{m['desc']}*")
            with col_m2:
                if m['id'].startswith("custom_"):
                    if st.button("🗑️ წაშლა", key=f"del_m_{m['id']}_{safe_username}"):
                        st.session_state.custom_missions = [cm for cm in st.session_state.custom_missions if cm['id'] != m['id']]
                        st.session_state.completed_missions.discard(m['id'])
                        save_user_data()
                        st.success("მისია წაიშალა!")
                        scroll_to_top()
                        st.rerun()
                else:
                    st.caption("საბაზისო მისია")

        st.write("")
        new_m_title = st.text_input("მისიის სათაური:", key=f"new_title_{safe_username}")
        new_m_desc = st.text_input("აღწერა:", key=f"new_desc_{safe_username}")
        if st.button("➕ მისიის დამატება", key=f"add_btn_{safe_username}"):
            if new_m_title and new_m_desc:
                new_id = f"custom_{int(get_now().timestamp())}"
                st.session_state.custom_missions.append({"title": new_m_title, "desc": new_m_desc, "id": new_id})
                save_user_data()
                st.success("მისია დაემატა!")
                scroll_to_top()
                st.rerun()

        st.divider()
        if st.button("🔄 დღის გადატვირთვა", key=f"reset_btn_{safe_username}"):
            st.session_state.completed_missions.clear()
            save_user_data()
            st.success("დღიური მისიები განახლდა!")
            scroll_to_top()
            st.rerun()

    # ---------------- შინაგანი ჭადრაკი ----------------
    elif st.session_state.nav_section == "♟️ შინაგანი ჭადრაკი":
        st.header("♟️ შინაგანი ჭადრაკი — დამკვირვებლის პოზიცია")
        st.caption("ნათელი დღეები • კრიზისული გამოწვევები • გააზრებული სვლები • სიმშვიდე")
        st.markdown("> *„თამაში არ მთავრდება გამარჯვებით ან დამარცხებით — მაშინ მთავრდება, როცა პაუზას, სიმართლესა და შინაგან სიფხიზლეს ირჩევ.“*")
        st.divider()

        st.subheader("1. 🧭 აირჩიე შენი მიმდინარე სამყარო:")
        col_state1, col_state2 = st.columns(2)
        with col_state1:
            green_state = st.selectbox("🌿 ნათელი დღეები", ["---"] + list(CHESS_STATES["green"].keys()), key=f"green_state_{safe_username}")
        with col_state2:
            dark_state = st.selectbox("🌑 რთული დღეები", ["---"] + list(CHESS_STATES["dark"].keys()), key=f"dark_state_{safe_username}")

        state_choice = None
        state_data = None
        if green_state != "---":
            state_choice = f"🟢 {green_state}"
            state_data = CHESS_STATES["green"][green_state]
        elif dark_state != "---":
            state_choice = f"🌑 {dark_state}"
            state_data = CHESS_STATES["dark"][dark_state]

        st.divider()

        if state_choice and state_data:
            st.subheader("🛡️ შენი განმარტება და ფსიქოლოგიური სვლა:")
            box_class = "chess-green" if green_state != "---" else "chess-dark"
            st.markdown(f'<div class="{box_class}">{state_data["meaning"]}</div>', unsafe_allow_html=True)
            st.markdown(f"""
            <div class="psych-tool-box">
                <div style="font-weight: 700; color: #0369A1; margin-bottom: 0.35rem;">🧠 ინსტრუმენტი: {state_data["method"]}</div>
                <div style="font-size: 0.95rem; line-height: 1.5;"><strong>პატარა სვლა:</strong> {state_data["action"]}</div>
            </div>
            """, unsafe_allow_html=True)

            st.write("")
            if st.session_state.get("chess_wave_active"):
                wave_text = st.empty()
                wave_bar = st.progress(0)
                for sec in range(1, 11):
                    wave_text.info(f"🌊 ტალღა გადის... ისუნთქე მშვიდად ({sec}/10 წამი)")
                    wave_bar.progress(sec / 10.0)
                    time.sleep(1)
                log_text = f"{today_str} | ♟️ {state_choice} ➔ 🛡️ *გაცნობიერებულია* ({state_data['method'].split('—')[0].strip()})"
                st.session_state.chess_history.append(log_text)
                add_xp_and_stars(xp_gain=10, stars_gain=1)
                st.session_state.chess_wave_active = False
                save_user_data()
                wave_text.success("✨ ტალღამ გადაიარა — სვლა ჩაიწერა (+10 XP | +1 ⭐).")
                st.balloons()
            else:
                if st.button("✅ ამის გაცნობიერება (+10 XP)", key=f"ack_{safe_username}", use_container_width=True):
                    st.session_state.chess_wave_active = True
                    scroll_to_top()
                    st.rerun()
        else:
            st.info("აირჩიე მდგომარეობა ზემოთ, რომ ნახო განმარტება და ფსიქოლოგიური სვლა.")

        st.divider()
        st.subheader("📜 შინაგანი ბრძოლებისა და ნათელი დღეების ისტორია")
        if st.session_state.chess_history:
            for history_item in reversed(st.session_state.chess_history[-6:]):
                st.markdown(f'<div class="game-card" style="padding: 0.8rem 1.2rem;">{history_item}</div>', unsafe_allow_html=True)
        else:
            st.write("ჯერ სვლები არ გაგიკეთებია.")

apply_pending_scroll_top()
