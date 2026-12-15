# Order Routing API



A Python REST API that automatically assigns delivery orders to the most suitable available driver and truck based on operational constraints.



## Features



\- Automatic driver and truck assignment.

\- Driver and truck availability management.

\- Single-order and batch-order routing.

\- Express-order prioritization.

\- Assignment retrieval, cancellation and completion.

\- SQLite database persistence.

\- Input validation and clear rejection reasons.

\- Automated unit and API tests.



## Technology Stack



\- Python 3.11

\- FastAPI

\- Pydantic

\- SQLite

\- Pytest

\- HTTPX



## Project Structure



\- data/ â€“ Sample CSV datasets.

\- docs/ â€“ Documentation and data dictionary.

\- scripts/ â€“ Sample data generation scripts.

\- src/ â€“ API, routing logic, database and schemas.

\- tests/ â€“ Automated tests.

\- ASSIGNMENT.md â€“ Original assignment brief.

\- requirements.txt â€“ Project dependencies.



## Setup



Create a virtual environment:



&#x20;   python -m venv .venv



Activate it on Windows:



&#x20;   .venv\\Scripts\\Activate.ps1



Install dependencies:



&#x20;   pip install -r requirements.txt



## Run the API



&#x20;   python -m uvicorn src.main:app --reload



API URL: http://127.0.0.1:8000



Interactive API documentation: http://127.0.0.1:8000/docs



## API Endpoints



| Method | Endpoint | Description |

|---|---|---|

| GET | /health | Health check |

| GET | /drivers | List drivers |

| GET | /trucks | List trucks |

| POST | /orders/route | Route a single order |

| POST | /orders/route-batch | Route multiple orders |

| GET | /assignments | List assignments |

| GET | /assignments/{order\_id} | Retrieve an assignment |

| DELETE | /assignments/{order\_id} | Cancel an assignment |

| POST | /assignments/{order\_id}/complete | Complete an assignment |



Driver and truck listing endpoints support the available\_only filter.



## Routing Constraints



The routing engine checks:



1\. Driver must be on duty.

2\. Truck must be available.

3\. Driver and truck must not have another open assignment.

4\. Truck must have sufficient weight and volume capacity.

5\. Temperature-controlled orders require refrigerated trucks.

6\. Hazmat orders require an approved truck and certified driver.

7\. Trucks with GVW above 7500 kg require an HMV-certified driver.

8\. Driver and truck must belong to the same depot.

9\. Estimated daily working hours must not exceed 9 hours.

10\. Pickup must be within 100 km of the depot.



The Haversine formula calculates geographic distances.



Trip duration uses an estimated speed of 40 km/h plus 30 minutes for handling.



## Assignment Scoring



Eligible combinations are ranked using truck capacity efficiency, driver qualifications, driver rating and estimated trip duration.



Express orders prioritize driver rating, while standard orders prioritize efficient truck utilization.



## Batch Routing



Batch requests prioritize express orders before standard orders.



## Assignment Lifecycle



Assignments are stored in SQLite.



\- Existing order requests return their recorded assignment.

\- Cancellation releases assigned resources.

\- Completion releases resources and updates the driver's daily driving hours.

\- Previously recorded order IDs cannot be reused.



## Run Tests



&#x20;   python -m pytest tests -v



The test suite covers routing constraints, API endpoints, assignment lifecycle, validation and batch routing.



## Assumptions



\- Depot coordinates are configured in the routing module.

\- Estimated travel speed is 40 km/h.

\- Handling time is 30 minutes.

\- Maximum daily working time is 9 hours.

\- Sample CSV files are provided.

\- SQLite is used for local persistence.



## Future Improvements



\- Integrate live GPS and traffic information.

\- Use a production-grade database.

\- Add authentication and role-based access.

\- Introduce advanced route optimization.



\---



Developed as part of the Furnishka technical assignment.

