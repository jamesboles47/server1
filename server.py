from fastapi import FastAPI, Header, HTTPException
import os
import subprocess

app = FastAPI()
API_KEY = os.getenv("API_KEY", "supersecret123")

@app.post("/run_xoso")
async def run_xoso(x_api_key: str = Header(default="")):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

    # chạy file python của bạn
    subprocess.Popen(["python", "hang 10 ngay LUC HAO.py"])
    return {"ok": True, "msg": "Đã chạy job Python!"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
