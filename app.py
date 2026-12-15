
import io, math
import cv2
import fitz
import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw

st.set_page_config(page_title="Operations Training Exam Grader", page_icon="📝", layout="centered")
st.title("Operations Training Department")
st.subheader("Automatic Exam Grading System — Questions 1–150")
st.caption("Mobile-friendly grading: upload a two-page scanned answer sheet (1–75 on page 1, 76–150 on page 2), review answers, and export results.")
st.markdown("""
<style>
  .block-container {max-width: 900px; padding-top: 1.1rem; padding-bottom: 3rem; padding-left: 1rem; padding-right: 1rem;}
  [data-testid="stFileUploader"] section {padding: 1rem; border-radius: 14px;}
  [data-testid="stButton"] button, [data-testid="stDownloadButton"] button {min-height: 3rem; width: 100%; border-radius: 12px; font-size: 1rem;}
  [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea, [data-testid="stSelectbox"] div {font-size: 1rem;}
  [data-testid="stDataFrame"], [data-testid="stDataEditor"] {font-size: 1rem;}
  h1 {font-size: clamp(1.6rem, 5vw, 2.3rem);}
  h2 {font-size: clamp(1.25rem, 4vw, 1.7rem);}
  @media (max-width: 640px) {
    .block-container {padding-left: .75rem; padding-right: .75rem;}
    [data-testid="stHorizontalBlock"] {flex-wrap: wrap; gap: .5rem;}
    [data-testid="column"] {min-width: 44% !important; flex: 1 1 44% !important;}
  }
</style>
""", unsafe_allow_html=True)

st.info("This prototype detects circled A–F choices on the matching answer-sheet layout. It flags uncertain marks for instructor review. Do not finalize grades until all answers have been checked.")

def parse_key(upload, pasted):
    key = {}
    if upload is not None:
        df = pd.read_csv(upload)
        cols = {c.lower().strip(): c for c in df.columns}
        if "question" not in cols or "answer" not in cols:
            raise ValueError("CSV must have columns named Question and Answer.")
        for _, row in df.iterrows():
            q = int(row[cols["question"]])
            a = str(row[cols["answer"]]).strip().upper()
            if a in list("ABCDEF"):
                key[q] = a
    elif pasted.strip():
        for line in pasted.splitlines():
            parts = line.replace(",", " ").replace(":", " ").split()
            if len(parts) >= 2 and parts[0].isdigit() and parts[1].upper() in list("ABCDEF"):
                key[int(parts[0])] = parts[1].upper()
    return key

def detect_marks(img, first_q):
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    gray = cv2.GaussianBlur(gray, (7, 7), 1.5)
    h, w = gray.shape
    circles = cv2.HoughCircles(
        gray, cv2.HOUGH_GRADIENT, dp=1.2, minDist=max(10, int(h*0.012)),
        param1=100, param2=24, minRadius=max(5, int(w*0.010)),
        maxRadius=max(10, int(w*0.035))
    )
    found = []
    if circles is not None:
        found = [tuple(v) for v in np.round(circles[0]).astype(int)]

    rows = []
    scale_x, scale_y = w/612.0, h/792.0
    for offset in range(75):
        q = first_q + offset
        col_idx = offset // 25
        row_idx = offset % 25
        x_start = [1.34*72, 3.95*72, 6.55*72][col_idx]
        y_pdf = 792 - 2.22*72 - row_idx*0.335*72
        cy = int((792-y_pdf)*scale_y)
        candidates = []
        for j, letter in enumerate("ABCDEF"):
            cx = int((x_start + j*0.285*72 + 3.0)*scale_x)
            near = [(math.hypot(x-cx, y-cy), x, y, r) for x,y,r in found
                    if math.hypot(x-cx, y-cy) <= max(16, int(w*0.025))]
            if near:
                d, x, y, r = min(near)
                confidence = max(0.0, 1.0-d/max(16,w*0.025))
                candidates.append((letter, confidence, (x,y,r)))
        candidates.sort(key=lambda z: z[1], reverse=True)
        if candidates and candidates[0][1] >= 0.30:
            conf = candidates[0][1]
            multiple = len(candidates)>1 and candidates[1][1] >= conf*0.80
            rows.append({"Question":q, "Detected":"" if multiple else candidates[0][0],
                         "Confidence":round(conf,2), "Review":"Multiple marks" if multiple else ("Check" if conf<0.55 else "Confirm"),
                         "Circle":candidates[0][2]})
        else:
            rows.append({"Question":q, "Detected":"", "Confidence":0.0, "Review":"No mark found", "Circle":None})
    return rows

def make_marked_pdf(images, rows_by_page, key):
    output = fitz.open()
    for page_index, (img, rows) in enumerate(zip(images, rows_by_page)):
        pil = Image.fromarray(img).convert("RGB")
        draw = ImageDraw.Draw(pil)
        correct = sum(bool(r["Detected"]) and key.get(r["Question"]) == r["Detected"] for r in rows)
        wrong = sum(bool(r["Detected"]) and r["Question"] in key and key[r["Question"]] != r["Detected"] for r in rows)
        for r in rows:
            if r["Detected"] and r["Question"] in key and key[r["Question"]] != r["Detected"] and r["Circle"]:
                x,y,rad = r["Circle"]
                draw.ellipse((x-rad-4,y-rad-4,x+rad+4,y+rad+4), outline="red", width=5)
        banner_h = 46
        draw.rectangle((8,pil.height-banner_h-8,pil.width-8,pil.height-8), fill="white", outline="black", width=2)
        draw.text((18,pil.height-banner_h+7),
                  f"Page {page_index+1} | Correct: {correct} | Incorrect: {wrong} | Blank/review: {75-correct-wrong}",
                  fill="black")
        buf=io.BytesIO()
        pil.save(buf,format="PNG")
        p=output.new_page(width=612,height=792)
        p.insert_image(p.rect,stream=buf.getvalue())
    data=output.tobytes()
    output.close()
    return data

with st.expander("1. Instructor answer key", expanded=True):
    key_file = st.file_uploader("Upload answer key CSV", type=["csv"], key="answer_key_csv")
    key_text = st.text_area("Or paste answers (one per line: question, answer)", height=180,
                            placeholder="1,A\\n2,C\\n...\\n150,F")
    st.caption("CSV columns must be Question,Answer. Valid choices: A–F.")
    try:
        answer_key = parse_key(key_file, key_text)
    except Exception as e:
        answer_key = {}
        st.error(str(e))
    st.write(f"**{len(answer_key)} valid answers loaded**")

st.header("2. Upload scanned answer sheets")
st.write("On your phone, tap the upload area and choose the scanned PDF from Files, Downloads, or your scanner app. For a complete exam, upload one PDF with page 1 = questions 1–75 and page 2 = questions 76–150.")
pdf_upload=st.file_uploader("Upload scanned answer-sheet PDF",type=["pdf"])
if pdf_upload:
    doc=fitz.open(stream=pdf_upload.read(),filetype="pdf")
    if len(doc)!=2:
        st.error(f"This exam expects exactly 2 pages (75 questions per page). Your PDF has {len(doc)} page(s).")
    else:
        images=[]
        detected_pages=[]
        for i,page in enumerate(doc):
            pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
            img=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,3)
            images.append(img)
            detected_pages.append(detect_marks(img,1+i*75))
        doc.close()

        st.header("3. Review detected answers")
        st.warning("Review and correct every row before finalizing. Faint circles, stray marks, skewed pages, or erasures can cause missed or uncertain detections.")
        reviewed=[]
        for i,rows in enumerate(detected_pages):
            with st.expander(f"Page {i+1}: Questions {rows[0]['Question']}–{rows[-1]['Question']}",expanded=True):
                st.image(images[i],caption="Scanned page",use_container_width=True)
                df=pd.DataFrame([{k:r[k] for k in ["Question","Detected","Confidence","Review"]} for r in rows])
                edited=st.data_editor(df,hide_index=True,use_container_width=True,
                    column_config={"Detected":st.column_config.SelectboxColumn("Answer",options=["","A","B","C","D","E","F"],required=False)})
                reviewed.append([{"Question":int(row["Question"]),"Detected":str(row["Detected"]).upper(),
                                  "Confidence":float(row["Confidence"]),"Review":str(row["Review"]),
                                  "Circle":rows[j]["Circle"]} for j,(_,row) in enumerate(edited.iterrows())])

        flat=[r for page in reviewed for r in page]
        if answer_key:
            scored=[]
            for r in flat:
                expected=answer_key.get(r["Question"],"")
                actual=r["Detected"]
                status="Correct" if actual and expected and actual==expected else ("Incorrect" if actual and expected else "Blank / answer key missing")
                scored.append({**r,"Correct answer":expected,"Result":status})
            score_df=pd.DataFrame(scored)
            n_correct=sum(x["Result"]=="Correct" for x in scored)
            n_wrong=sum(x["Result"]=="Incorrect" for x in scored)
            n_blank=len(scored)-n_correct-n_wrong
            denom=sum(bool(x["Correct answer"]) for x in scored)
            pct=n_correct/denom*100 if denom else 0
            st.header("4. Final results")
            c1,c2,c3,c4=st.columns(4)
            c1.metric("Correct",n_correct)
            c2.metric("Incorrect",n_wrong)
            c3.metric("Blank / key missing",n_blank)
            c4.metric("Score",f"{pct:.1f}%")
            st.dataframe(score_df[["Question","Detected","Correct answer","Result"]],use_container_width=True,hide_index=True)
            st.download_button("Download grading report CSV",score_df.to_csv(index=False).encode("utf-8"),
                               file_name="exam_grading_report_1-150.csv",mime="text/csv")
            st.download_button("Download marked PDF",make_marked_pdf(images,reviewed,answer_key),
                               file_name="graded_exam_1-150.pdf",mime="application/pdf")
        else:
            st.warning("Load the instructor answer key to calculate scores and create the marked PDF.")
else:
    st.markdown("### Quick start")
    st.markdown("1. Create an answer key CSV with columns `Question,Answer` and rows 1 through 150.\\n2. Print the matching two-page answer sheet.\\n3. Scan both pages into one PDF at 200–300 dpi.\\n4. Upload, review detections, and download the marked PDF and score report.")
