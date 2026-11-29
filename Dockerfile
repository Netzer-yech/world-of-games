# The score web service (MainScores.py) as an image; build it from the repo root: docker build .

# A small Debian with Python 3.14, the same version as the local venv
FROM python:3.14-slim

# The app's files live in /app; the next lines (and the start command) run from here
WORKDIR /app

# Requirements alone first: this layer and the install stay cached until requirements.txt changes
COPY requirements.txt .
# Install Flask (and requests) inside the image; --no-cache-dir keeps pip's download cache out of it
RUN pip install --no-cache-dir -r requirements.txt

# The starting score: 0 = no wins yet (task 10 puts it in the image; Part 3 moves score data out)
# hadolint ignore=DL3059
RUN echo 0 > /Scores.txt
# Tells Utils.py where the score file is inside the container (the task 8 env var)
ENV WOG_SCORES_FILE_PATH=/Scores.txt

# Only the service's code (MainScores imports Score, which imports Utils); last, as it changes most
COPY app/MainScores.py app/Score.py app/Utils.py ./

# Documents the internal port Flask listens on; docker run -p 8777:5000 maps the host to it
EXPOSE 5000

# Start the web server; the list form lets Ctrl+C and docker stop reach Python directly
CMD ["python", "MainScores.py"]
