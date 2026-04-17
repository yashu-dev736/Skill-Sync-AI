import os
import re
import random
from flask import Flask, render_template, request, flash, redirect, url_for, session
from PyPDF2 import PdfReader
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_career_app'
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

ALLOWED_EXTENSIONS = {'txt', 'pdf'}

# Simulated Career Database and Required Skills
CAREERS_DB = {
    "Frontend Developer": ["html", "css", "javascript", "react", "vue", "angular", "ui/ux", "git"],
    "Backend Developer": ["python", "java", "node.js", "databases", "sql", "api", "git", "linux", "aws"],
    "Full Stack Developer": ["html", "css", "javascript", "react", "python", "node.js", "sql", "git"],
    "Data Analyst": ["python", "sql", "excel", "tableau", "statistics", "data analysis", "pandas"],
    "Data Scientist": ["python", "machine learning", "statistics", "sql", "pandas", "numpy", "scikit-learn"],
    "AI Engineer": ["python", "deep learning", "tensorflow", "pytorch", "nlp", "computer vision"],
    "Machine Learning Engineer": ["python", "machine learning", "algorithms", "scikit-learn", "deployment"],
    "Software Developer": ["python", "java", "c++", "oop", "data structures", "algorithms", "git"]
}

# General industry required skills (for skill gap detection baseline)
INDUSTRY_REQUIRED = ["python", "sql", "git", "communication", "problem solving", "cloud", "agile", "teamwork", "javascript", "api"]

def load_skills_db():
    skills = set()
    try:
        with open('skills_db.txt', 'r') as f:
            for line in f:
                skill = line.strip().lower()
                if skill:
                    skills.add(skill)
    except FileNotFoundError:
        print("skills_db.txt not found. Using empty skills db.")
    return skills

SKILLS_DB = load_skills_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(filepath):
    text = ""
    try:
        with open(filepath, 'rb') as f:
            reader = PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + " "
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text

def extract_text_from_txt(filepath):
    text = ""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()
    except Exception as e:
        print(f"Error reading TXT: {e}")
    return text

def parse_resume(filepath, filename):
    if filename.endswith('.pdf'):
        return extract_text_from_pdf(filepath)
    elif filename.endswith('.txt'):
        return extract_text_from_txt(filepath)
    return ""

def extract_skills(text):
    text_lower = text.lower()
    found_skills = set()
    for skill in SKILLS_DB:
        escaped_skill = re.escape(skill)
        pattern = r'(?<![a-zA-Z])' + escaped_skill + r'(?![a-zA-Z])'
        if re.search(pattern, text_lower):
            found_skills.add(skill)
    return list(found_skills)

class CurrentSessionInfo:
    def __init__(self):
        self.resume_text = ""
        self.found_skills = []
        
session_info = CurrentSessionInfo()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'resume' not in request.files:
            flash('No file part')
            return redirect(request.url)
        
        file = request.files['resume']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
            
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Parse and extract
            text = parse_resume(filepath, filename)
            skills = extract_skills(text)
            
            # Update 'session'
            session_info.resume_text = text
            session_info.found_skills = skills
            
            return redirect(url_for('resume'))
            
    return render_template('index.html')

@app.route('/resume')
def resume():
    return render_template('resume.html', skills=session_info.found_skills, text_preview=session_info.resume_text[:1000] + "..." if len(session_info.resume_text) > 1000 else session_info.resume_text)

@app.route('/ats')
def ats():
    found_skills = session_info.found_skills
    target_skills = INDUSTRY_REQUIRED
    
    match_count = sum(1 for skill in found_skills if skill in target_skills)
    missing_skills = [skill for skill in target_skills if skill not in found_skills]
    
    score = int((match_count / len(target_skills)) * 100) if target_skills else 0
    
    return render_template('ats1.html', score=score, found_skills=found_skills, missing_skills=missing_skills)

@app.route('/skill-gap')
def skill_gap():
    found_skills = session_info.found_skills
    missing_skills = [skill for skill in INDUSTRY_REQUIRED if skill not in found_skills]
    present_skills = [skill for skill in INDUSTRY_REQUIRED if skill in found_skills]
    
    return render_template('skill_gap.html', missing_skills=missing_skills, present_skills=present_skills)

@app.route('/career')
def career():
    found_skills_set = set(session_info.found_skills)
    predictions = []
    
    for title, req_skills in CAREERS_DB.items():
        req_set = set(req_skills)
        match = found_skills_set.intersection(req_set)
        missing = req_set.difference(found_skills_set)
        
        match_percentage = int((len(match) / len(req_set)) * 100) if req_set else 0
        
        predictions.append({
            "title": title,
            "match_percentage": match_percentage,
            "required": req_skills,
            "present": list(match),
            "missing": list(missing)
        })
    
    predictions = sorted(predictions, key=lambda x: x['match_percentage'], reverse=True)
    
    return render_template('career.html', predictions=predictions)

@app.route('/interview')
def interview():
    # Placeholder for interview logic, optionally pass skills or predicted careers
    found_skills = session_info.found_skills
    return render_template('interview.html', skills=found_skills)

@app.route('/companies')
def companies():
    target_companies = [
        {
            "name": "Amazon",
            "logo": "https://upload.wikimedia.org/wikipedia/commons/a/a9/Amazon_logo.svg",
            "role": "SDE (Software Development Engineer)",
            "tech_stack": ["Java", "C++", "Python", "AWS", "DynamoDB", "Spring Boot", "System Design"],
            "description": "Amazon focuses heavily on Data Structures, Algorithms, and scalable System Design. Experience with AWS ecosystem is a huge plus.",
            "current_project": "Project Rufus & Generative AI Integration",
            "project_description": "Building conversational AI shopping assistants and expanding AWS Bedrock capabilities for enterprise customers.",
            "project_tech_stack": ["Python", "LLMs", "AWS Bedrock", "Vector Databases", "PyTorch"]
        },
        {
            "name": "Microsoft",
            "logo": "https://upload.wikimedia.org/wikipedia/commons/9/96/Microsoft_logo_%(2012%).svg",
            "role": "AI Software Engineer",
            "tech_stack": ["C#", ".NET", "Azure", "C++", "SQL Server", "TypeScript", "React"],
            "description": "Microsoft emphasizes strong object-oriented programming, cloud computing (Azure), and modern web/desktop frameworks.",
            "current_project": "Copilot Ecosystem",
            "project_description": "Integrating generative AI deeply into Windows, Office 365, and GitHub to automate workflows and assist developers natively.",
            "project_tech_stack": ["C#", "Semantic Kernel", "Azure OpenAI", "TypeScript", "LangChain"]
        },
        {
            "name": "Google",
            "logo": "https://upload.wikimedia.org/wikipedia/commons/2/2f/Google_2015_logo.svg",
            "role": "Machine Learning Engineer",
            "tech_stack": ["C++", "Java", "Python", "Go", "Kubernetes", "TensorFlow", "Angular"],
            "description": "Google looks for exceptional algorithmic problem-solving skills, scalability, and contributions to open source technologies.",
            "current_project": "Gemini & AI Overviews",
            "project_description": "Advancing multi-modal LLM search experiences, AI Overviews, and autonomous agents in the Google ecosystem.",
            "project_tech_stack": ["Python", "JAX", "TensorFlow", "Go", "BigQuery"]
        },
        {
            "name": "Meta",
            "logo": "https://upload.wikimedia.org/wikipedia/commons/7/7b/Meta_Platforms_Inc._logo.svg",
            "role": "AR/VR & AI Engineer",
            "tech_stack": ["React", "React Native", "PHP/Hack", "GraphQL", "Python", "C++"],
            "description": "Meta prioritizes fast-paced development, deep understanding of web architecture (React/GraphQL), and massive data handling.",
            "current_project": "Llama 3 & Reality Labs (Metaverse)",
            "project_description": "Developing open-source LLMs (Llama architecture) and building hardware/software for the next iteration of AR glasses.",
            "project_tech_stack": ["C++", "PyTorch", "React 3D", "Computer Vision", "Rust"]
        }
    ]
    return render_template('companies.html', companies=target_companies, your_skills=session_info.found_skills)

@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json()
    question_idx = data.get('question_index', 0)
    lang = data.get('lang', 'en-US')
    
    questions = {
        'en-US': [
            "Hello! I am Sam. Let's start the mock interview. Could you introduce yourself and give a brief overview of your background?",
            "That's great. What would you say is your strongest technical skill?",
            "Can you tell me about a recent project where you had to overcome a difficult challenge?",
            "Where do you see yourself growing in the next three to five years?",
            "Thank you for sharing. We have concluded the mock interview. You can review your recording if needed."
        ],
        'hi-IN': [
            "नमस्ते! मैं सैम हूँ। चलिए मॉक इंटरव्यू शुरू करते हैं। क्या आप अपना परिचय दे सकते हैं?",
            "यह बहुत अच्छा है। आप अपना सबसे मजबूत तकनीकी कौशल क्या कहेंगे?",
            "क्या आप मुझे किसी हालिया प्रोजेक्ट के बारे में बता सकते हैं जहाँ आपको किसी कठिन चुनौती का सामना करना पड़ा हो?",
            "अगले तीन से पाँच वर्षों में आप खुद को कहाँ आगे बढ़ते हुए देखते हैं?",
            "साझा करने के लिए धन्यवाद। हमने मॉक इंटरव्यू समाप्त कर लिया है।"
        ],
        'te-IN': [
            "నమస్కారం! నేను సామ్. మాక్ ఇంటర్వ్యూ ప్రారంభిద్దాం. దయచేసి మిమ్మల్ని మీరు పరిచయం చేసుకోండి?",
            "చాలా సంతోషం. మీ అద్భుతమైన సాంకేతిక నైపుణ్యం ఏమిటి?",
            "మీరు కష్టమైన సవాలును అధిగమించవలసి వచ్చిన ఇటీవలి ప్రాజెక్ట్ గురించి నాకు చెప్పగలరా?",
            "రాబోయే మూడు నుండి ఐదేళ్లలో మీరు ఎక్కడ ఉంటారని భావిస్తున్నారు?",
            "పంచుకున్నందుకు ధన్యవాదాలు. మేము మాక్ ఇంటర్వ్యూను ముగించాము."
        ]
    }
    
    # Fallback to English if language not found
    current_questions = questions.get(lang, questions['en-US'])
    
    if question_idx < len(current_questions):
        reply = current_questions[question_idx]
        next_idx = question_idx + 1
    else:
        if lang == 'hi-IN':
            reply = "इंटरव्यू अब समाप्त हो गया है। आपका दिन शुभ हो!"
        elif lang == 'te-IN':
            reply = "ఇంటర్వ్యూ ఇప్పుడు ముగిసింది. శుభ దినం!"
        else:
            reply = "The interview is now over. Have a great day!"
        next_idx = -1
        
    return {"reply": reply, "next_index": next_idx}

ASSESSMENT_DB = {
    "easy": [
        {"id": "e1", "q": "What is Python?", "options": ["Programming Language", "Snake", "Algorithm", "Database"], "a": "Programming Language"},
        {"id": "e2", "q": "What does SQL stand for?", "options": ["Structured Query Language", "Simple Query Logic", "System Question Language", "None"], "a": "Structured Query Language"},
        {"id": "e3", "q": "What is HTML used for?", "options": ["Styling", "Web Structure", "Database", "Networking"], "a": "Web Structure"},
        {"id": "e4", "q": "Which of these is a valid boolean?", "options": ["True", "Yes", "Positive", "100"], "a": "True"},
        {"id": "e5", "q": "Are strings mutable in Python?", "options": ["True", "False"], "a": "False"},
        {"id": "e6", "q": "What is the capital of Data Science?", "options": ["Python", "Java", "C", "HTML"], "a": "Python"},
    ],
    "medium": [
        {"id": "m1", "q": "What is a REST API?", "options": ["Architectural Style", "Database", "Programming Language", "Compiler"], "a": "Architectural Style"},
        {"id": "m2", "q": "Which data structure uses LIFO?", "options": ["Queue", "Stack", "Array", "Tree"], "a": "Stack"},
        {"id": "m3", "q": "What is a Git merge conflict?", "options": ["Two commits changing the same line", "Corrupted file", "Network error", "Missing access rights"], "a": "Two commits changing the same line"},
        {"id": "m4", "q": "What is Docker used for?", "options": ["Containerization", "Database", "UI Design", "Data Analysis"], "a": "Containerization"},
        {"id": "m5", "q": "Time complexity of Binary Search?", "options": ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "a": "O(log n)"},
        {"id": "m6", "q": "Which is not an OOP concept?", "options": ["Polymorphism", "Encapsulation", "Compilation", "Inheritance"], "a": "Compilation"},
    ],
    "hard": [
        {"id": "h1", "q": "What does CAP theorem stand for in distributed systems?", "options": ["Consistency, Availability, Partition tolerance", "Compute, Array, Process", "Control, Access, Permissions", "None"], "a": "Consistency, Availability, Partition tolerance"},
        {"id": "h2", "q": "What is a memory leak?", "options": ["Unreleased allocated memory", "Missing RAM", "Disk crash", "CPU overload"], "a": "Unreleased allocated memory"},
        {"id": "h3", "q": "What is the difference between a mutex and a semaphore?", "options": ["Mutex is binary, Semaphore is an integer", "No difference", "Semaphore is faster", "Mutex is for networking only"], "a": "Mutex is binary, Semaphore is an integer"},
        {"id": "h4", "q": "Time complexity of quicksort in the worst case?", "options": ["O(n log n)", "O(n^2)", "O(1)", "O(log n)"], "a": "O(n^2)"},
        {"id": "h5", "q": "What is dependency injection?", "options": ["Design pattern", "Database vulnerability", "Network attack", "Package manager"], "a": "Design pattern"},
        {"id": "h6", "q": "How does Garbage Collection in Java work?", "options": ["Automatically freeing unreferenced objects", "Deleting log files", "Clearing disk space", "Restarting server"], "a": "Automatically freeing unreferenced objects"},
    ]
}

@app.route('/take_test')
def take_test():
    easy_q = random.sample(ASSESSMENT_DB["easy"], min(5, len(ASSESSMENT_DB["easy"])))
    medium_q = random.sample(ASSESSMENT_DB["medium"], min(5, len(ASSESSMENT_DB["medium"])))
    hard_q = random.sample(ASSESSMENT_DB["hard"], min(5, len(ASSESSMENT_DB["hard"])))
    
    questions = easy_q + medium_q + hard_q
    # Shuffle options for each question
    for q in questions:
        random.shuffle(q["options"])
        
    return render_template('take_test.html', questions=questions)

@app.route('/submit_test', methods=['POST'])
def submit_test():
    score = 0
    total = 15
    for q_type in ASSESSMENT_DB.values():
        for q in q_type:
            user_ans = request.form.get(q['id'])
            if user_ans and user_ans == q['a']:
                score += 1
                
    if score >= 13:
        rating = "Excellent"
        status = "Verified"
    elif score >= 10:
        rating = "Good"
        status = "Verified"
    elif score >= 6:
        rating = "Average"
        status = "Unverified"
    else:
        rating = "Bad"
        status = "Unverified"
        
    session['skill_status'] = status
    session['skill_score'] = score
        
    return render_template('test_result.html', score=score, total=total, rating=rating, status=status)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        session['logged_in'] = True
        flash('Login successful! Welcome back.')
        return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        session['logged_in'] = True
        flash('Account successfully registered! You are now logged in.')
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    flash('You have been logged out successfully.')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
