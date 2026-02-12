1. Project Title
AI-Based Problem Visualizer

2. Description
This project aims to help STEM learners better understand  word problems by converting natural-language problem statements into interactive visual simulations. Instead of relying only on text and equations, the system enables users to explore concepts like motion and forces through simple, dynamic visual models with real-time parameter control.

3. Tech Stack Used
This project is a Python 3 + Streamlit interactive STEM web app using Plotly for visualizations and custom simulation models for physics, math, and biology.
It includes an NLP-based AI layer to parse word problems and an assessment engine for skill scoring and misconception detection, deployable via Streamlit Cloud or locally.

4. How to Run the Project
Clone the repository.
Install the required dependencies.
Open the frontend in a browser.
Enter a word problem and interact with the generated simulation.

5. Dependencies
This project uses Streamlit and Plotly for the interactive web interface and visualizations, with NumPy, Pandas, SciPy, and Scikit-learn powering data processing and simulations.
It incorporates LightGBM and PyTorch-based Sentence Transformers for AI/NLP capabilities, along with Pydantic for data validation and structured modeling.


6. Any Important Instructions
The system uses simplified visual representations (dots with labels) instead of complex objects.
Ensure the problem is clearly written in natural language.
This project is intended for educational and learning purposes only.
