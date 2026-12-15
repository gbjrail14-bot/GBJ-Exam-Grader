# Operations Training Exam Grader — Mobile-Friendly Version

This version has a mobile-friendly layout for Android phones, iPhones, and tablets. It uses large touch controls and keeps the answer-key setup on the main screen rather than in a side panel.

## Important: what "mobile-friendly" means
This is a responsive web app, not a native Play Store/App Store app. It opens in a phone browser once the Streamlit app is hosted on a computer/server or deployed to a hosting service. A phone can then upload a scanned PDF from Files, Downloads, Google Drive, or a scanner app.

## Run locally on a computer
Install Python 3.10+, then:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Use from a phone on the same Wi-Fi
Start the app on a computer with:
```bash
streamlit run app.py --server.address 0.0.0.0
```
Find the computer's local IP address, then open `http://COMPUTER-IP:8501` in the phone browser. Both devices must be on the same Wi-Fi network. Allow port 8501 through the computer firewall if prompted.

## Use from anywhere
To use it away from the same Wi-Fi, the app needs to be deployed to a secure hosting service. Do not upload student names, IDs, or exam results to a public or unapproved hosting service. Use an organization-approved host with access controls.

## Grading workflow
1. Open the app on your phone browser.
2. Load the instructor answer-key CSV or paste the answers.
3. Upload the two-page scanned exam PDF.
4. Review and correct the detected answers.
5. Download the marked PDF and CSV score report.

## Validation warning
The circle-recognition logic is still a prototype. Test it with real marked answer sheets and review every detected answer before grades are finalized, especially for certification or employment decisions.
