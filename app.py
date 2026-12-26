from flask import Flask, render_template, request
from agent import ask_database

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def index():

    question = ""

    sql = ""

    result = None

    answer = ""

    error = ""

    corrected = False

    if request.method == "POST":
        question = request.form.get(
            "question",
            ""
        ).strip()

        if question:
            try:
                response = ask_database(
                    question
                )
                sql = response["sql"]

                result = response["result"]

                answer = response["answer"]

                corrected = response[
                    "corrected"
                ]
            except Exception as e:

                error = str(e)

                print(e)


    return render_template(
        "index.html",
        question=question,
        sql=sql,
        result=result,
        answer=answer,
        error=error,
        corrected=corrected
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
