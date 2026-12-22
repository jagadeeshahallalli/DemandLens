# DemandLens - Intelligent Retail Forecasting Platform

DemandLens is a full-stack machine learning application for retail sales forecasting, analytics and inventory planning.

## Features

- User registration and JWT authentication
- User-specific CSV datasets
- Automated data validation
- Interactive sales analytics dashboard
- Time-series feature engineering
- Seasonal Naive, Random Forest and XGBoost forecasting
- Chronological training, validation and testing
- MAE, RMSE and WAPE model evaluation
- 7-day and 30-day demand forecasts
- Intelligent inventory recommendations
- Cloud database integration

## Technology Stack

- Frontend: React, Vite, Tailwind CSS, Recharts
- Backend: Python, FastAPI
- Machine Learning: Scikit-learn, XGBoost
- Data Processing: Pandas, NumPy
- Database: SQLite locally, TiDB Cloud for deployment
- Authentication: JWT, Argon2
- Containerization: Docker

## Forecasting Methodology

Models are selected using validation MAE and evaluated on a separate chronological test period. Recursive forecasts use historical observations and previously predicted values rather than future actual sales.

## Dataset

The application includes a synthetic demonstration dataset with 4320 daily sales records.

Real-data validation uses the Online Retail dataset:

Chen, D. (2015). Online Retail. UCI Machine Learning Repository.
https://doi.org/10.24432/C5BW33

License: Creative Commons Attribution 4.0 International.

The derived dataset contains 2984 daily records across eight selected products. Product selection uses the training period only. Cancellations are excluded and dates without observed sales are filled with zero.

Observed sales are used as a proxy for demand. Inventory recommendations are illustrative and are not production supply-chain decisions.

## Architecture

React Frontend -> FastAPI Backend -> Machine Learning Engine
                                  -> TiDB Cloud Database

## Author

Jagadeesha G H
B.Tech CSE - Data Science
Dayananda Sagar University

## Status

Developed, cloud deployed and functionally tested.


## Live Deployment

- Live Website: https://demand-lens-jade.vercel.app/
- Backend API: https://demandlens-yybg.onrender.com
- Health Check: https://demandlens-yybg.onrender.com/api/health

### Cloud Architecture

- Frontend: Vercel
- Backend: Render with Docker
- Database: TiDB Cloud
- Version Control: GitHub

Free backend hosting may require a cold start.
