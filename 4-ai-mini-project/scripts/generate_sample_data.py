"""Generates the SYNTHETIC sample catalogue (data/course_catalogue.csv, 110 rows)
and a small test file with a circular prerequisite (data/test_circular_prereq.csv).
Run from the repo root:  python scripts/generate_sample_data.py
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import recommender as rec  # noqa: E402

B, I, A = "Beginner", "Intermediate", "Advanced"
# (title, level, hours, skills;separated, prerequisite) - prerequisite: None | local index | title of another track's course
TRACKS = [
 [("Excel for Data Analysis",B,10,"excel;spreadsheets;data cleaning",None),
  ("Statistics Fundamentals",B,15,"statistics;probability;descriptive statistics",None),
  ("SQL for Beginners",B,12,"sql;databases;queries",None),
  ("Data Analysis with Pandas",I,16,"pandas;data analysis;data wrangling","Python Programming Basics"),
  ("Data Visualization with Matplotlib",I,12,"data visualization;matplotlib;seaborn",3),
  ("Power BI Dashboards",I,14,"power bi;dashboards;business intelligence",0),
  ("Advanced SQL for Analytics",I,14,"sql;window functions;analytics",2),
  ("Exploratory Data Analysis in Practice",I,18,"eda;data storytelling;data analysis",3),
  ("A/B Testing and Inferential Statistics",A,16,"hypothesis testing;ab testing;statistics",1),
  ("Data Analyst Capstone Portfolio",A,25,"portfolio;case study;data analysis;sql",7)],
 [("Python Programming Basics",B,15,"python;programming basics;variables;loops",None),
  ("Python Functions and Modules",B,10,"python;functions;modules",0),
  ("Object-Oriented Python",I,14,"python;oop;classes",1),
  ("Python File Handling and APIs",I,12,"python;apis;json;file handling",1),
  ("Python Testing with Pytest",I,8,"python;testing;pytest",2),
  ("Web Scraping with Python",I,10,"web scraping;python;beautifulsoup",3),
  ("Python Automation Projects",I,12,"automation;python;scripting",3),
  ("Advanced Python Concurrency",A,12,"python;concurrency;asyncio",2),
  ("Building REST APIs with FastAPI",A,16,"fastapi;rest api;python",3),
  ("Python Packaging and Deployment",A,8,"packaging;deployment;python",4)],
 [("Math for Machine Learning",B,14,"linear algebra;calculus;math for ml",None),
  ("Machine Learning Fundamentals",I,20,"machine learning;scikit-learn;supervised learning","Data Analysis with Pandas"),
  ("Feature Engineering",I,12,"feature engineering;preprocessing;machine learning",1),
  ("Model Evaluation and Tuning",I,10,"model evaluation;hyperparameter tuning;cross validation",1),
  ("Unsupervised Learning",I,12,"clustering;pca;unsupervised learning",1),
  ("Deep Learning with TensorFlow",A,24,"deep learning;neural networks;tensorflow",3),
  ("Computer Vision Essentials",A,20,"computer vision;cnn;image classification",5),
  ("Natural Language Processing Basics",A,20,"nlp;text processing;transformers",5),
  ("MLOps Fundamentals",A,16,"mlops;model deployment;monitoring",3),
  ("Machine Learning Capstone",A,30,"capstone;machine learning;portfolio",3)],
 [("Introduction to Generative AI",B,6,"generative ai;llm basics;ai ethics",None),
  ("Prompt Engineering Essentials",B,8,"prompt engineering;llm;prompting",0),
  ("Building Apps with LLM APIs",I,12,"llm api;groq;python",1),
  ("Streamlit for AI Apps",I,8,"streamlit;ui;python","Python Functions and Modules"),
  ("Retrieval Augmented Generation",A,16,"rag;embeddings;vector databases",2),
  ("LLM Evaluation and Safety",A,10,"llm evaluation;responsible ai;safety",2),
  ("AI Agents and Tool Use",A,14,"ai agents;tool use;function calling",2),
  ("Fine-tuning Language Models",A,18,"fine-tuning;llm;transformers",2),
  ("Generative AI Capstone",A,24,"capstone;generative ai;portfolio",4),
  ("Responsible AI and Governance",I,8,"responsible ai;ai governance;bias",0)],
 [("HTML and CSS Basics",B,12,"html;css;web basics",None),
  ("JavaScript Fundamentals",B,16,"javascript;dom;es6",0),
  ("Responsive Web Design",B,10,"responsive design;flexbox;css grid",0),
  ("React Fundamentals",I,18,"react;components;hooks",1),
  ("State Management in React",I,10,"redux;state management;react",3),
  ("Node.js and Express",I,16,"node.js;express;backend",1),
  ("MongoDB for Developers",I,10,"mongodb;nosql;databases",5),
  ("Full Stack MERN Project",A,30,"mern;full stack;portfolio",6),
  ("TypeScript for Developers",I,12,"typescript;types;javascript",1),
  ("Web Performance and Accessibility",A,10,"web performance;accessibility;seo",3)],
 [("Java Programming Basics",B,18,"java;oop basics;syntax",None),
  ("Java Collections and Generics",I,12,"java;collections;generics",0),
  ("Java OOP Design",I,14,"java;oop;design patterns",0),
  ("JDBC and Databases with Java",I,10,"jdbc;sql;java",1),
  ("Spring Boot Fundamentals",I,18,"spring boot;rest api;java",2),
  ("Spring Data JPA",A,12,"jpa;hibernate;spring boot",4),
  ("Spring Security",A,12,"spring security;jwt;authentication",4),
  ("Microservices with Spring Cloud",A,20,"microservices;spring cloud;java",5),
  ("Java Testing with JUnit",I,8,"junit;mockito;testing",2),
  ("Java Full Stack Capstone",A,28,"java;full stack;portfolio",5)],
 [("Linux Command Line Basics",B,10,"linux;shell;command line",None),
  ("Git and GitHub Essentials",B,6,"git;github;version control",None),
  ("Networking Fundamentals",B,10,"networking;tcp/ip;dns",None),
  ("Cloud Computing Concepts",B,8,"cloud;iaas;paas",2),
  ("Docker Containers",I,12,"docker;containers;devops",0),
  ("CI/CD with GitHub Actions",I,10,"ci/cd;github actions;automation",1),
  ("Kubernetes Essentials",A,18,"kubernetes;orchestration;devops",4),
  ("Infrastructure as Code with Terraform",A,14,"terraform;iac;cloud",3),
  ("Cloud Monitoring and Logging",I,8,"monitoring;logging;observability",3),
  ("DevOps Capstone Pipeline",A,24,"devops;ci/cd;portfolio",5)],
 [("Cybersecurity Fundamentals",B,10,"cybersecurity;threats;security basics",None),
  ("Network Security",I,14,"network security;firewalls;vpn",0),
  ("Web Application Security",I,14,"owasp;web security;xss",0),
  ("Cryptography Basics",I,10,"cryptography;encryption;hashing",0),
  ("Ethical Hacking Introduction",I,16,"ethical hacking;penetration testing;kali linux",1),
  ("Security Operations and SIEM",A,16,"soc;siem;incident response",1),
  ("Digital Forensics Basics",A,14,"digital forensics;evidence;investigation",4),
  ("Cloud Security",A,12,"cloud security;iam;compliance",1),
  ("Secure Coding Practices",I,10,"secure coding;vulnerabilities;owasp",2),
  ("Cybersecurity Capstone",A,24,"capstone;cybersecurity;portfolio",5)],
 [("Design Thinking Basics",B,8,"design thinking;user research;empathy",None),
  ("UI Design Principles",B,10,"ui design;typography;color theory",0),
  ("Figma for Beginners",B,10,"figma;prototyping;wireframes",1),
  ("UX Research Methods",I,12,"ux research;interviews;usability testing",0),
  ("Interaction Design",I,12,"interaction design;user flows;micro interactions",2),
  ("Design Systems",A,14,"design systems;components;accessibility",4),
  ("Mobile App Design",I,14,"mobile design;ios;android",2),
  ("UX Writing",I,8,"ux writing;microcopy;content design",1),
  ("Usability Testing in Practice",A,10,"usability testing;analytics;ux research",3),
  ("UI/UX Portfolio Project",A,24,"portfolio;case study;ui ux",5)],
 [("Digital Marketing Foundations",B,10,"digital marketing;marketing basics;channels",None),
  ("SEO Fundamentals",B,10,"seo;keywords;on page seo",0),
  ("Content Marketing",B,8,"content marketing;copywriting;blogging",0),
  ("Social Media Marketing",I,10,"social media;campaigns;engagement",0),
  ("Google Ads and PPC",I,12,"google ads;ppc;paid media",0),
  ("Email Marketing Automation",I,8,"email marketing;automation;crm",2),
  ("Marketing Analytics with GA4",I,12,"google analytics;marketing analytics;kpis",0),
  ("Advanced SEO and Technical Audits",A,12,"technical seo;site audits;seo",1),
  ("Conversion Rate Optimization",A,10,"cro;ab testing;landing pages",6),
  ("Digital Marketing Capstone",A,20,"capstone;digital marketing;portfolio",4)],
 [("Kotlin Basics",B,14,"kotlin;programming basics;android",None),
  ("Android Studio and UI Layouts",B,12,"android;ui layouts;xml",0),
  ("Jetpack Compose",I,16,"jetpack compose;android ui;kotlin",1),
  ("Android Data Storage with Room",I,10,"room;sqlite;android",1),
  ("Networking with Retrofit",I,10,"retrofit;rest api;android",1),
  ("Android Architecture MVVM",A,14,"mvvm;architecture;android",2),
  ("Firebase for Mobile Apps",I,10,"firebase;authentication;android",4),
  ("Android Testing",A,8,"android testing;espresso;unit testing",5),
  ("Publishing to Play Store",A,6,"play store;release;app signing",5),
  ("Android Capstone App",A,26,"capstone;android;portfolio",5)],
]
PROVIDERS = ["SampleLearn", "DemoAcademy", "CodePath Sample", "SkillBridge Demo"]
HEADER = rec.REQUIRED_COLUMNS

rows, title_to_id, n = [], {}, 0
for track in TRACKS:                       # pass 1: ids
    for t in track:
        n += 1
        title_to_id[t[0]] = f"C{n:03d}"
n = 0
for track in TRACKS:                       # pass 2: rows
    ids = [title_to_id[t[0]] for t in track]
    for i, (title, level, hours, skills, pre) in enumerate(track):
        n += 1
        pre_id = "" if pre is None else (ids[pre] if isinstance(pre, int) else title_to_id[pre])
        rows.append([f"C{n:03d}", title, PROVIDERS[n % 4], level, hours, skills, pre_id])

with open(ROOT / "data" / "course_catalogue.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(HEADER); w.writerows(rows)

# test fixture: a 3-course loop (C901->C902->C903->C901), a course hanging off the loop, one missing prerequisite
fx = [
 ["C101","Python Basics (test)","SampleLearn",B,12,"python;programming basics","" ],
 ["C102","Pandas Analysis (test)","SampleLearn",I,14,"pandas;data analysis","C101"],
 ["C103","Dashboards (test)","SampleLearn",I,10,"data visualization;dashboards","C102"],
 ["C901","Loop A (test)","SampleLearn",I,8,"data analysis;sql","C903"],
 ["C902","Loop B (test)","SampleLearn",I,8,"data analysis;sql","C901"],
 ["C903","Loop C (test)","SampleLearn",I,8,"data analysis;sql","C902"],
 ["C904","Depends on loop (test)","SampleLearn",A,8,"data analysis;sql","C903"],
 ["C950","Orphan prerequisite (test)","SampleLearn",A,8,"data analysis","C999"],
]
with open(ROOT / "data" / "test_circular_prereq.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(HEADER); w.writerows(fx)

# self-check of the sample data
df, notes = rec.clean_catalogue(rec.read_catalogue(ROOT / "data" / "course_catalogue.csv"))
assert len(df) >= 100 and not notes, notes
rank = df.set_index("course_id")["level"].map(rec.LEVEL_RANK)
for r in df.itertuples():
    if r.prerequisite_id:
        assert rank[r.prerequisite_id] <= rank[r.course_id], r
print(f"OK: {len(df)} courses written to data/course_catalogue.csv")
