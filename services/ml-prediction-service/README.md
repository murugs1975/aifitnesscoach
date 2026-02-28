# ML Prediction Service

## Service Overview

The ML Prediction Service is a core component of the AI Fitness Coach platform, responsible for generating intelligent health predictions, risk assessments, and readiness scores. This service leverages machine learning models to analyze user health data and provide actionable insights.

### Key Capabilities

- **Health Predictions**: Forecast fatigue levels 24-48 hours in advance based on training load, sleep patterns, and physiological markers
- **Risk Assessments**: Calculate injury risk scores using biomechanical data, training history, and recovery metrics
- **Readiness Scores**: Generate daily readiness scores (1-100) combining HRV, sleep quality, subjective wellness, and training load
- **Recovery Estimation**: Predict optimal recovery times based on workout intensity and individual recovery patterns
- **Anomaly Detection**: Identify unusual patterns in health metrics that may indicate overtraining, illness, or other health concerns

## Tech Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Language | Python | 3.11+ |
| Web Framework | FastAPI | 0.104+ |
| Numerical Computing | NumPy | 1.26+ |
| Data Processing | Pandas | 2.1+ |
| Machine Learning | Scikit-learn | 1.3+ |
| ASGI Server | Uvicorn | 0.24+ |

## Service Configuration

- **Port**: 8006
- **Base URL**: `http://localhost:8006`
- **API Version**: v1
- **Health Check**: `GET /health`

## ML Model Descriptions

### 1. Fatigue Prediction Model

- **Type**: Gradient Boosting Regressor
- **Input Features**: Training load (TRIMP), sleep duration, sleep quality, HRV, previous day fatigue
- **Output**: Fatigue score (0-100) with confidence interval
- **Prediction Window**: 24-48 hours
- **Update Frequency**: Daily

### 2. Injury Risk Model

- **Type**: Random Forest Classifier
- **Input Features**: Acute:chronic workload ratio, training monotony, muscle imbalances, previous injuries, fatigue level
- **Output**: Risk category (low/medium/high) with probability scores
- **Risk Factors**: Identifies top contributing factors

### 3. Readiness Score Model

- **Type**: Ensemble (XGBoost + Neural Network)
- **Input Features**: HRV (rMSSD, SDNN), sleep metrics, subjective wellness, training load, recovery status
- **Output**: Readiness score (1-100) with component breakdown
- **Calibration**: Personalized to individual baselines

### 4. Recovery Estimation Model

- **Type**: Survival Analysis (Cox Proportional Hazards)
- **Input Features**: Workout type, intensity, duration, muscle groups, current fatigue, sleep quality
- **Output**: Estimated recovery time (hours) with confidence interval
- **Personalization**: Adapts to individual recovery patterns

### 5. Anomaly Detection Model

- **Type**: Isolation Forest + LSTM Autoencoder
- **Input Features**: All health metrics time series
- **Output**: Anomaly flags with severity scores
- **Detection Types**: Point anomalies, contextual anomalies, collective anomalies

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the service
uvicorn src.main:app --host 0.0.0.0 --port 8006 --reload

# Run tests
pytest tests/ -v
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/predict/{user_id}/fatigue` | Get fatigue prediction |
| GET | `/predict/{user_id}/injury-risk` | Get injury risk assessment |
| GET | `/predict/{user_id}/readiness` | Get daily readiness score |
| GET | `/predict/{user_id}/recovery` | Get recovery time estimation |
| GET | `/predict/{user_id}/anomalies` | Get health anomaly detection |
| GET | `/predict/{user_id}/all` | Get all predictions combined |
| GET | `/health` | Service health check |
| GET | `/models/status` | ML models status |

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | Service port | 8006 |
| `LOG_LEVEL` | Logging level | INFO |
| `MODEL_PATH` | Path to ML models | ./models |
| `CACHE_TTL` | Prediction cache TTL (seconds) | 300 |
| `MAX_WORKERS` | Prediction workers | 4 |

## Related Services

- **Health Data Service** (Port 8003): Provides health metrics for predictions
- **Workout Service** (Port 8002): Provides training data
- **User Profile Service** (Port 8001): Provides user baselines and preferences

## Documentation

- [API Specification](docs/api/openapi.yaml)
- [Requirements](docs/REQUIREMENTS.md)
- [User Journeys](docs/user-journeys/README.md)
