# app.py

from flask import Flask, render_template, request, session, jsonify, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import random
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'ai_topic_assistant_secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['REMEMBER_COOKIE_DURATION'] = 60 * 60 * 24 * 30  # 30 days

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'


# ── Models ───────────────────────────────────────────────────────
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    joined = db.Column(db.DateTime, default=datetime.utcnow)
    sessions = db.relationship('SessionRecord', backref='user', lazy=True)


class SessionRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    topic = db.Column(db.String(100))
    score = db.Column(db.Integer)
    total = db.Column(db.Integer)
    mode = db.Column(db.String(20))
    date = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ── Questions by topic and level ─────────────────────────────────
practice_questions = {
    "Python": {
        "beginner": [
            ("What is a variable in Python?", "A variable is a named container that stores a value, e.g. x = 5."),
            ("What is a list in Python?", "A list is an ordered, mutable collection defined with square brackets, e.g. [1, 2, 3]."),
            ("What does print() do?", "The print() function outputs text or values to the console."),
            ("What is a string in Python?", "A string is a sequence of characters enclosed in quotes, e.g. 'hello'."),
            ("How do you write a comment in Python?", "Use the # symbol before the text, e.g. # this is a comment."),
        ],
        "intermediate": [
            ("What is a dictionary in Python?", "A dictionary stores key-value pairs in curly braces, e.g. {'name': 'Ali'}."),
            ("Explain the difference between a tuple and a list.", "A tuple is immutable and uses parentheses; a list is mutable and uses square brackets."),
            ("What is a for loop in Python?", "A for loop iterates over a sequence like a list or range, executing a block of code each iteration."),
            ("What does the len() function do?", "len() returns the number of items in an object like a list, string, or dictionary."),
            ("What is list comprehension?", "List comprehension is a concise way to create lists, e.g. [x*2 for x in range(5)]."),
        ],
        "advanced": [
            ("What are decorators in Python?", "Decorators are functions that wrap another function to extend its behavior without modifying it, using @syntax."),
            ("What is a generator in Python?", "A generator is a function that yields values one at a time using the yield keyword, saving memory."),
            ("Explain *args and **kwargs.", "*args passes a variable number of positional arguments; **kwargs passes a variable number of keyword arguments."),
            ("What is the GIL in Python?", "The Global Interpreter Lock (GIL) allows only one thread to execute Python bytecode at a time."),
            ("What is monkey patching?", "Monkey patching is dynamically modifying a class or module at runtime to change or extend its behavior."),
        ]
    },
    "Machine Learning": {
        "beginner": [
            ("What is machine learning?", "Machine learning is a branch of AI where systems learn from data to make predictions without being explicitly programmed."),
            ("What is a dataset?", "A dataset is a collection of data used to train and evaluate machine learning models."),
            ("What is a label in ML?", "A label is the output or target variable that the model is trained to predict."),
            ("What is a feature in ML?", "A feature is an individual measurable property or input variable used to train a model."),
            ("What is classification?", "Classification is a type of ML task where the model predicts which category an input belongs to."),
        ],
        "intermediate": [
            ("What is supervised learning?", "Supervised learning trains a model on labeled input-output pairs to predict outputs for new inputs."),
            ("What is overfitting?", "Overfitting is when a model learns training data too well including noise, causing poor performance on new data."),
            ("What is a confusion matrix?", "A confusion matrix shows the counts of true/false positives and negatives to evaluate classification performance."),
            ("What is cross-validation?", "Cross-validation splits data into multiple folds to train and test the model, giving a more reliable performance estimate."),
            ("What is the difference between regression and classification?", "Regression predicts continuous values; classification predicts discrete categories."),
        ],
        "advanced": [
            ("What is a neural network?", "A neural network is a layered system of nodes that learns patterns from data by adjusting weights through backpropagation."),
            ("What is gradient descent?", "Gradient descent is an optimization algorithm that minimizes a loss function by iteratively adjusting model parameters."),
            ("What is regularization?", "Regularization adds a penalty to the loss function to reduce overfitting by discouraging large model weights."),
            ("What is the vanishing gradient problem?", "The vanishing gradient problem occurs when gradients become too small during backpropagation, preventing deep networks from learning."),
            ("What is transfer learning?", "Transfer learning reuses a pre-trained model on a new but related task, saving time and data requirements."),
        ]
    },
    "Web Development": {
        "beginner": [
            ("What is HTML?", "HTML (HyperText Markup Language) is the standard language for creating and structuring web pages."),
            ("What does CSS stand for?", "CSS stands for Cascading Style Sheets, used to style and layout HTML elements."),
            ("What is a browser?", "A browser is a software application used to access and display web pages, e.g. Chrome, Firefox."),
            ("What is a hyperlink?", "A hyperlink is a clickable link in HTML created with the <a> tag that navigates to another page or resource."),
            ("What is a web server?", "A web server is software that serves web pages to clients over the internet using HTTP."),
        ],
        "intermediate": [
            ("What is the difference between GET and POST?", "GET retrieves data and appends it to the URL; POST sends data in the request body, used for forms."),
            ("What is JavaScript used for?", "JavaScript adds interactivity and dynamic behavior to web pages, running in the browser."),
            ("What is the DOM?", "The DOM (Document Object Model) is a tree representation of an HTML page that JavaScript can manipulate."),
            ("What is responsive design?", "Responsive design makes web pages adapt their layout to different screen sizes using CSS media queries."),
            ("What is a REST API?", "A REST API uses HTTP methods to allow communication between a client and server in a stateless way."),
        ],
        "advanced": [
            ("What is CORS?", "CORS (Cross-Origin Resource Sharing) is a browser security feature that controls how resources are shared across different origins."),
            ("What is server-side rendering vs client-side rendering?", "SSR renders HTML on the server before sending it; CSR renders HTML in the browser using JavaScript."),
            ("What is a WebSocket?", "A WebSocket provides a persistent two-way communication channel between client and server over a single connection."),
            ("What is JWT?", "JWT (JSON Web Token) is a compact token used for securely transmitting authentication information between parties."),
            ("What is a CDN?", "A CDN (Content Delivery Network) distributes static assets across servers worldwide to reduce latency."),
        ]
    },
    "Data Science": {
        "beginner": [
            ("What is data science?", "Data science is the field of extracting insights and knowledge from structured and unstructured data."),
            ("What is a CSV file?", "A CSV (Comma-Separated Values) file stores tabular data in plain text with values separated by commas."),
            ("What is data visualization?", "Data visualization represents data graphically using charts and graphs to identify patterns and insights."),
            ("What is an outlier?", "An outlier is a data point that differs significantly from other observations in a dataset."),
            ("What is pandas?", "Pandas is a Python library for data manipulation and analysis, providing DataFrame and Series structures."),
        ],
        "intermediate": [
            ("What is data cleaning?", "Data cleaning fixes or removes incorrect, corrupted, duplicate, or missing data from a dataset."),
            ("What is a DataFrame?", "A DataFrame is a 2D labeled data structure in pandas with rows and columns, similar to a spreadsheet."),
            ("What is the difference between mean and median?", "Mean is the average of all values; median is the middle value. Median is less affected by outliers."),
            ("What is correlation?", "Correlation measures the statistical relationship between two variables, ranging from -1 to 1."),
            ("What is feature engineering?", "Feature engineering creates new input features from raw data to improve model performance."),
        ],
        "advanced": [
            ("What is PCA?", "PCA (Principal Component Analysis) reduces dimensionality by transforming features into uncorrelated principal components."),
            ("What is A/B testing?", "A/B testing compares two versions of something by exposing different groups to each and measuring outcomes."),
            ("What is the bias-variance tradeoff?", "The bias-variance tradeoff balances underfitting (high bias) and overfitting (high variance) to achieve good generalization."),
            ("What is time series analysis?", "Time series analysis studies data points collected over time to identify trends, seasonality, and patterns."),
            ("What is NLP?", "NLP (Natural Language Processing) enables machines to understand, interpret, and generate human language."),
        ]
    },
    "Cybersecurity": {
        "beginner": [
            ("What is cybersecurity?", "Cybersecurity is the practice of protecting systems, networks, and data from digital attacks and unauthorized access."),
            ("What is a password?", "A password is a secret string used to authenticate a user's identity when accessing a system."),
            ("What is malware?", "Malware is malicious software designed to damage, disrupt, or gain unauthorized access to systems."),
            ("What is phishing?", "Phishing tricks users into revealing sensitive information via fake emails or websites."),
            ("What is antivirus software?", "Antivirus software detects and removes malicious programs from a computer system."),
        ],
        "intermediate": [
            ("What is a firewall?", "A firewall monitors and controls network traffic based on security rules to block unauthorized access."),
            ("What is encryption?", "Encryption converts data into a coded format so only authorized parties with the key can read it."),
            ("What is two-factor authentication?", "2FA requires a second verification step beyond a password, adding an extra layer of security."),
            ("What is a VPN?", "A VPN encrypts internet traffic and hides the user's IP address for privacy and security."),
            ("What is SQL injection?", "SQL injection is an attack where malicious SQL code is inserted into a query to manipulate a database."),
        ],
        "advanced": [
            ("What is a zero-day vulnerability?", "A zero-day vulnerability is a software flaw unknown to the vendor that attackers can exploit before a patch is released."),
            ("What is penetration testing?", "Penetration testing simulates cyberattacks on a system to identify and fix security vulnerabilities."),
            ("What is the difference between symmetric and asymmetric encryption?", "Symmetric uses one key for both encryption and decryption; asymmetric uses a public key to encrypt and a private key to decrypt."),
            ("What is a man-in-the-middle attack?", "A MITM attack intercepts communication between two parties to eavesdrop or alter the data being exchanged."),
            ("What is OWASP?", "OWASP (Open Web Application Security Project) is a nonprofit that publishes security standards and the top 10 web vulnerabilities list."),
        ]
    },
    "Cloud Computing": {
        "beginner": [
            ("What is cloud computing?", "Cloud computing delivers computing services like storage and servers over the internet on demand."),
            ("What is AWS?", "AWS (Amazon Web Services) is Amazon's cloud platform offering 200+ services for computing, storage, and more."),
            ("What is a virtual machine?", "A virtual machine is a software emulation of a physical computer that runs an operating system and applications."),
            ("What is storage in the cloud?", "Cloud storage saves data on remote servers accessible over the internet, e.g. Amazon S3."),
            ("What is a cloud region?", "A cloud region is a geographic area containing multiple data centers where cloud services are hosted."),
        ],
        "intermediate": [
            ("What is the difference between IaaS, PaaS, and SaaS?", "IaaS provides infrastructure, PaaS provides a development platform, SaaS provides ready-to-use software over the internet."),
            ("What is auto-scaling?", "Auto-scaling automatically adjusts computing resources based on demand to maintain performance and reduce cost."),
            ("What is a load balancer?", "A load balancer distributes incoming traffic across multiple servers to ensure availability and reliability."),
            ("What is serverless computing?", "Serverless computing runs code in response to events without managing servers, e.g. AWS Lambda."),
            ("What is a container?", "A container packages an application and its dependencies into a portable unit that runs consistently across environments."),
        ],
        "advanced": [
            ("What is Kubernetes?", "Kubernetes is an open-source system for automating deployment, scaling, and management of containerized applications."),
            ("What is a microservices architecture?", "Microservices architecture breaks an application into small, independent services that communicate via APIs."),
            ("What is cloud-native development?", "Cloud-native development builds applications designed to run in cloud environments using containers, microservices, and CI/CD."),
            ("What is a multi-cloud strategy?", "A multi-cloud strategy uses services from multiple cloud providers to avoid vendor lock-in and improve resilience."),
            ("What is infrastructure as code?", "Infrastructure as code manages and provisions infrastructure through machine-readable configuration files, e.g. Terraform."),
        ]
    },
    "Databases": {
        "beginner": [
            ("What is a database?", "A database is an organized collection of structured data stored and accessed electronically."),
            ("What is a table in a database?", "A table organizes data into rows and columns, similar to a spreadsheet."),
            ("What is SQL?", "SQL (Structured Query Language) is used to create, read, update, and delete data in relational databases."),
            ("What is a primary key?", "A primary key uniquely identifies each record in a database table, ensuring no duplicates."),
            ("What is a query?", "A query is a request to retrieve or manipulate data in a database, written in SQL."),
        ],
        "intermediate": [
            ("What is the difference between SQL and NoSQL?", "SQL databases are relational with structured tables; NoSQL databases are non-relational with flexible formats like JSON."),
            ("What is a JOIN in SQL?", "A JOIN combines rows from two or more tables based on a related column, e.g. INNER JOIN returns matching rows."),
            ("What is normalization?", "Normalization organizes a database to reduce redundancy and improve data integrity through normal forms."),
            ("What is an index in a database?", "An index speeds up data retrieval by creating a lookup structure on one or more columns."),
            ("What is a foreign key?", "A foreign key is a column that references the primary key of another table to establish a relationship."),
        ],
        "advanced": [
            ("What is ACID in databases?", "ACID stands for Atomicity, Consistency, Isolation, Durability — properties that guarantee reliable database transactions."),
            ("What is database sharding?", "Sharding splits a large database into smaller pieces called shards distributed across multiple servers for scalability."),
            ("What is a stored procedure?", "A stored procedure is a precompiled set of SQL statements stored in the database and executed as a unit."),
            ("What is the CAP theorem?", "The CAP theorem states a distributed system can only guarantee two of three: Consistency, Availability, Partition tolerance."),
            ("What is query optimization?", "Query optimization improves query performance by choosing the most efficient execution plan using indexes and rewrites."),
        ]
    },
    "Networking": {
        "beginner": [
            ("What is a network?", "A network is a group of connected devices that can communicate and share resources with each other."),
            ("What is an IP address?", "An IP address is a unique numerical label assigned to each device on a network for identification."),
            ("What is Wi-Fi?", "Wi-Fi is a wireless networking technology that allows devices to connect to the internet without cables."),
            ("What is a router?", "A router is a device that forwards data packets between networks and connects devices to the internet."),
            ("What is bandwidth?", "Bandwidth is the maximum rate of data transfer across a network connection, measured in Mbps or Gbps."),
        ],
        "intermediate": [
            ("What is DNS?", "DNS (Domain Name System) translates domain names like google.com into IP addresses computers use."),
            ("What is the difference between TCP and UDP?", "TCP is reliable and ordered; UDP is faster but does not guarantee delivery, used for streaming and gaming."),
            ("What is a VPN?", "A VPN encrypts your internet connection and hides your IP address for privacy and security."),
            ("What is a subnet?", "A subnet divides a network into smaller segments to improve performance and security."),
            ("What is HTTP vs HTTPS?", "HTTP transfers data in plain text; HTTPS encrypts data using SSL/TLS for secure communication."),
        ],
        "advanced": [
            ("What is BGP?", "BGP (Border Gateway Protocol) is the routing protocol that manages how data is routed between different networks on the internet."),
            ("What is a DDoS attack?", "A DDoS attack floods a server with traffic from multiple sources to overwhelm and take it offline."),
            ("What is NAT?", "NAT (Network Address Translation) maps private IP addresses to a public IP address to allow internet access."),
            ("What is SDN?", "SDN (Software-Defined Networking) separates the network control plane from the data plane for centralized management."),
            ("What is network latency?", "Network latency is the time it takes for data to travel from source to destination, measured in milliseconds."),
        ]
    }
}

# flat topics dict for the old quiz mode
topics = {t: [q for level in levels.values() for q, _ in level]
          for t, levels in practice_questions.items()}

correct_answers = {q: a for levels in practice_questions.values()
                   for qs in levels.values() for q, a in qs}


@app.route('/')
@login_required
def home():
    return render_template('index.html', topics=topics.keys())


# ── Auth Routes ───────────────────────────────────────────────────
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
        else:
            user = User(username=username,
                        password=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            login_user(user, remember=True)
            return redirect(url_for('home'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            remember = request.form.get('remember') == '1'
            login_user(user, remember=remember)
            return redirect(url_for('home'))
        flash('Invalid username or password.', 'error')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    records = SessionRecord.query.filter_by(user_id=current_user.id).order_by(SessionRecord.date.desc()).limit(10).all()
    total_sessions = SessionRecord.query.filter_by(user_id=current_user.id).count()
    best = db.session.query(db.func.max(SessionRecord.score)).filter_by(user_id=current_user.id).scalar() or 0
    avg = db.session.query(db.func.avg(SessionRecord.score)).filter_by(user_id=current_user.id).scalar()
    avg = round(avg, 1) if avg else 0
    return render_template('dashboard.html', records=records,
                           total_sessions=total_sessions, best=best, avg=avg)


@app.route('/topic')
@login_required
def topic():
    selected = request.args.get('topic')
    questions = topics.get(selected, [])
    return render_template('topic.html', topic=selected, questions=questions)


@app.route('/submit', methods=['POST'])
@login_required
def submit():
    answers = request.form
    score = 0
    results = []
    for question, answer in answers.items():
        correct = correct_answers.get(question, '')
        grade, grade_label, grade_tip = grade_answer(answer, correct)
        if grade == 'excellent':
            score += 25
        elif grade == 'good':
            score += 15
        elif grade == 'average':
            score += 5
        results.append({
            'question': question,
            'user_answer': answer,
            'correct_answer': correct or 'No recommendation available.',
            'grade': grade,
            'grade_label': grade_label,
            'grade_tip': grade_tip
        })
    record = SessionRecord(user_id=current_user.id, topic=request.args.get('topic', 'Quiz'),
                           score=score, total=len(results)*25, mode='quiz')
    db.session.add(record)
    db.session.commit()
    return render_template('result.html', score=score, results=results)


# ── AI Agent Mode ───────────────────────────────────────────────

agent_paths = {
    "Data Scientist":        "data science, machine learning, statistics, pandas, Python, data visualization, and model evaluation",
    "Backend Developer":     "backend development, REST APIs, databases, authentication, Docker, and server-side programming",
    "Cybersecurity Analyst": "cybersecurity, network security, encryption, penetration testing, and security best practices",
    "Cloud Engineer":        "cloud computing, AWS, infrastructure as code, Kubernetes, auto-scaling, and DevOps",
    "ML Engineer":           "machine learning engineering, neural networks, model deployment, MLOps, and deep learning"
}


@app.route('/agent')
@login_required
def agent():
    return render_template('agent.html', paths=agent_paths.keys())


@app.route('/agent/chat', methods=['POST'])
@login_required
def agent_chat():
    from groq import Groq
    data = request.get_json()
    user_message = data.get('message', '').strip()
    path = data.get('path', 'Software Engineer')
    history = data.get('history', [])

    topic_focus = agent_paths.get(path, 'software engineering')
    username = current_user.username

    system_prompt = f"""You are Alex, a friendly and professional AI interviewer conducting a live job interview for the role of {path}.
You are interviewing {username}.
Your job is to:
- Ask one relevant technical interview question at a time about {topic_focus}
- Listen to the candidate's answer and respond naturally like a real human interviewer
- Give brief encouraging or constructive feedback on their answer (1-2 sentences)
- Then ask the next related question
- Keep responses concise and conversational (max 3 sentences)
- Sound warm, professional and human — not robotic
- Do NOT use bullet points or markdown in your responses
- After 6-7 exchanges, wrap up the interview naturally and give a brief overall assessment"""

    messages = [{'role': 'system', 'content': system_prompt}]
    for h in history:
        messages.append({'role': h['role'], 'content': h['content']})
    messages.append({'role': 'user', 'content': user_message})

    client = Groq(api_key=data.get('api_key', ''))
    try:
        completion = client.chat.completions.create(
            model='llama-3.3-70b-versatile',
            messages=messages,
            max_tokens=150,
            temperature=0.75
        )
        reply = completion.choices[0].message.content.strip()
        return jsonify({'reply': reply})
    except Exception as e:
        return jsonify({'error': 'API error: ' + str(e)}), 400


# ── Practice Mode ────────────────────────────────────────────────

@app.route('/practice')
@login_required
def practice():
    topic = request.args.get('topic')
    level = request.args.get('level', 'beginner')
    session['topic'] = topic
    session['level'] = level
    session['score'] = 0
    session['asked'] = []
    session['streak'] = 0
    q, a = _pick_question(topic, level, [])
    session['current_q'] = q
    session['current_a'] = a
    return render_template('practice.html', topic=topic, level=level,
                           question=q, number=1)


@app.route('/practice/answer', methods=['POST'])
@login_required
def practice_answer():
    data = request.get_json()
    answer = data.get('answer', '').strip()
    question = session.get('current_q')
    correct = session.get('current_a')
    level = session.get('level', 'beginner')
    topic = session.get('topic')
    asked = session.get('asked', [])
    streak = session.get('streak', 0)
    score = session.get('score', 0)

    grade, grade_label, grade_tip = grade_answer(answer, correct)
    is_correct = grade in ('good', 'excellent')

    if is_correct:
        streak += 1
        score += 10 if grade == 'excellent' else 6
        if streak >= 3:
            if level == 'beginner':
                level = 'intermediate'
            elif level == 'intermediate':
                level = 'advanced'
            streak = 0
    else:
        streak = 0
        if score > 0:
            score -= 2

    asked.append(question)
    session['asked'] = asked
    session['level'] = level
    session['streak'] = streak
    session['score'] = score

    next_q, next_a = _pick_question(topic, level, asked)
    session['current_q'] = next_q
    session['current_a'] = next_a

    return jsonify({
        'correct': is_correct,
        'correct_answer': correct,
        'next_question': next_q,
        'level': level,
        'score': score,
        'streak': streak,
        'grade': grade,
        'grade_label': grade_label,
        'grade_tip': grade_tip
    })


def _pick_question(topic, level, asked):
    pool = practice_questions.get(topic, {}).get(level, [])
    available = [(q, a) for q, a in pool if q not in asked]
    if not available:
        available = pool
    return random.choice(available) if available else ("No more questions.", "")


def grade_answer(user_answer, correct_answer):
    from difflib import SequenceMatcher

    if not user_answer or len(user_answer.strip()) < 8:
        return 'worst', '🔴 Worst', 'Try to write a complete answer.'

    user = user_answer.lower().strip()
    correct = correct_answer.lower().strip()

    stop = {'a','an','the','is','are','was','were','in','of','to','and','or',
            'it','its','that','this','for','with','on','at','by','be','as',
            'do','does','what','how','why','which','who','can','will','not',
            'but','so','if','then','also','just','very','more','most','some'}

    # signal 1 — sequence similarity (handles rephrasing well)
    seq_score = SequenceMatcher(None, user, correct).ratio()

    # signal 2 — meaningful keyword overlap
    user_kw = set(user.split()) - stop
    correct_kw = set(correct.split()) - stop
    kw_score = len(user_kw & correct_kw) / len(correct_kw) if correct_kw else 0

    # signal 3 — partial word matching (catches synonyms/stems)
    partial = sum(
        1 for cw in correct_kw
        if any(cw[:5] in uw or uw[:5] in cw for uw in user_kw)
    ) / len(correct_kw) if correct_kw else 0

    # signal 4 — length ratio (penalise very short answers)
    len_ratio = min(len(user.split()) / max(len(correct.split()), 1), 1.0)

    # weighted final score
    score = (seq_score * 0.35) + (kw_score * 0.30) + (partial * 0.25) + (len_ratio * 0.10)

    if score >= 0.55:
        return 'excellent', '⭐ Excellent', 'Outstanding! Your answer covers the concept very well.'
    elif score >= 0.35:
        return 'good', '🟢 Good', 'Good answer! You captured the main idea clearly.'
    elif score >= 0.18:
        return 'average', '🟡 Average', 'Decent attempt. Try to include more key details.'
    else:
        return 'worst', '🔴 Worst', 'Your answer needs more detail. Review the recommended answer.'


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
