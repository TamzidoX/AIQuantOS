from flask import Flask, render_template, request

app = Flask(__name__)

@app.route("/")
def index():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login():

    server = request.form.get("server")
    account = request.form.get("account")
    password = request.form.get("password")

    # Replace this with your actual authentication logic.
    return f"""
    <h2>Credentials Received</h2>

    <p><b>Server:</b> {server}</p>
    <p><b>Account:</b> {account}</p>
    <p><b>Password:</b> {'*' * len(password)}</p>

    <a href="/">Back</a>
    """

if __name__ == "__main__":
    app.run(debug=True)