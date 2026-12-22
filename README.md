# Premier League Predictor

A small Flask web app that estimates the outcome of a Premier League match. Pick a home and an away team to see:

- Home win, draw and away win probabilities
- Expected goals, over 2.5 goals and both teams to score
- Each team's form over its last 5 league matches, compared with the season
- A short written summary of the matchup

Match and table data come from [football-data.org](https://www.football-data.org).

## Requirements

- Python 3.9 or newer
- A free API key from [football-data.org](https://www.football-data.org)

## Setup

```bash
git clone https://github.com/anassot/pl-predictor.git
cd pl-predictor

Recommendation! Create a virtual environment:
python -m venv .venv
source .venv/bin/activate  #Windows: .venv\Scripts\activate

pip install -r requirements.txt

Create a `.env` file in the project root:
FOOTBALL_DATA_API_KEY=your_key_from_football-data.org

Start the app: python run.py

Then open http://127.0.0.1:5000.
```

> `run.py` starts Flask in debug mode. Use it for local development only. For deployment, turn debug off and use a production server.

## Configuration

Set these in `.env` or as environment variables.

| Variable | Default | Description |
|---|---|---|
| `FOOTBALL_DATA_API_KEY` | (empty) | Required. Your API key |
| `API_BASE` | `https://api.football-data.org/v4` | API base URL |
| `SECRET_KEY` | `dev-secret-change-me` | Flask secret key. Change it outside local development |
| `MATCHES_TTL` | `300` | How long match results are cached, in seconds |
| `STANDINGS_TTL` | `300` | How long the league table is cached, in seconds |

The cache is held in memory, so it is cleared when the app restarts.



## How the model works

The model is a Poisson model with a Dixon-Coles adjustment, using finished Premier League matches only.

1. **Season ratings.** Each team's attack and defence are measured against the league average. Recent matches count more (60-day half-life), and ratings are pulled towards the average so that small samples don't dominate.
2. **Form ratings.** The same ratings are calculated from the last 5 matches.
3. **Combined rating.** Form counts for up to 30%, and season ratings for the rest.
4. **Expected goals.** Attack, opposing defence, the league scoring average and home advantage give an expected goals figure for each side.
5. **Probabilities.** A score grid from 0-0 to 10-10 is built, adjusted for low scores (rho = -0.10) and summed into the outcomes.

A rating of 1.00 is league average. For **attack, higher is better**. For **defence, lower is better**.

The settings are constants at the top of `app/services/model.py`.


## Limitations

- Injuries, suspensions, transfers, cup and European matches are not considered.
- Predictions are less reliable early in the season, when few matches have been played.
- The free API plan has a request limit (about 10 per minute). The app retries once, then shows an error.

The probabilities are statistical estimates, not betting advice.
