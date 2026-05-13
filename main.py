from fastapi import FastAPI, Depends, Request, HTTPException, Response
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
import models, schemas
from database import engine, SessionLocal
import secrets
 
models.Base.metadata.create_all(bind=engine)
 
app = FastAPI(title="Clínica Veterinária")
 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
 
templates = Jinja2Templates(directory="templates")
 
# ── Sessões em memória ─────────────────────────────────
sessoes_ativas = set()
 
# ── Credenciais (simples, sem banco) ──────────────────
USUARIOS = {
    "admin": "1234",
    "vitoria": "vet2025",
}
 
# ── Schema de login ────────────────────────────────────
class LoginData(BaseModel):
    usuario: str
    senha: str
 
# ── Verificar se está logado ───────────────────────────
def verificar_sessao(request: Request):
    token = request.cookies.get("sessao")
    if not token or token not in sessoes_ativas:
        return False
    return True
 
# ── Banco de dados ─────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
 
# ── Rota: página de login ──────────────────────────────
@app.get("/", response_class=HTMLResponse)
def pagina_login(request: Request):
    if verificar_sessao(request):
        return RedirectResponse(url="/sistema")
    return templates.TemplateResponse(request=request, name="login.html")
 
# ── Rota: processar login ──────────────────────────────
@app.post("/login")
def fazer_login(dados: LoginData, response: Response):
    senha_correta = USUARIOS.get(dados.usuario)
    if not senha_correta or senha_correta != dados.senha:
        raise HTTPException(status_code=401, detail="Credenciais inválidas")
    
    token = secrets.token_hex(32)
    sessoes_ativas.add(token)
    
    response = JSONResponse(content={"ok": True})
    response.set_cookie(
        key="sessao",
        value=token,
        httponly=True,
        max_age=3600 * 8  # 8 horas
    )
    return response
 
# ── Rota: sistema principal (protegida) ────────────────
@app.get("/sistema", response_class=HTMLResponse)
def pagina_sistema(request: Request):
    if not verificar_sessao(request):
        return RedirectResponse(url="/")
    return templates.TemplateResponse(request=request, name="index.html")
 
# ── Rota: logout ───────────────────────────────────────
@app.get("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get("sessao")
    if token:
        sessoes_ativas.discard(token)
    resp = RedirectResponse(url="/")
    resp.delete_cookie("sessao")
    return resp
 
# ── Animais ────────────────────────────────────────────
@app.post("/animais/", response_model=schemas.AnimalResponse)
def criar_animal(request: Request, animal: schemas.AnimalCreate, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = models.Animal(**animal.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj
 
@app.get("/animais/", response_model=list[schemas.AnimalResponse])
def listar_animais(request: Request, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    return db.query(models.Animal).all()
 
@app.delete("/animais/{animal_id}")
def deletar_animal(request: Request, animal_id: int, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = db.get(models.Animal, animal_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Animal não encontrado")
    db.delete(obj); db.commit()
    return {"ok": True}
 
# ── Tutores ────────────────────────────────────────────
@app.post("/tutores/", response_model=schemas.TutorResponse)
def criar_tutor(request: Request, tutor: schemas.TutorCreate, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = models.Tutor(**tutor.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj
 
@app.get("/tutores/", response_model=list[schemas.TutorResponse])
def listar_tutores(request: Request, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    return db.query(models.Tutor).all()
 
@app.delete("/tutores/{tutor_id}")
def deletar_tutor(request: Request, tutor_id: int, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = db.get(models.Tutor, tutor_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")
    db.delete(obj); db.commit()
    return {"ok": True}
 
# ── Veterinários ───────────────────────────────────────
@app.post("/veterinarios/", response_model=schemas.VeterinarioResponse)
def criar_veterinario(request: Request, vet: schemas.VeterinarioCreate, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = models.Veterinario(**vet.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj
 
@app.get("/veterinarios/", response_model=list[schemas.VeterinarioResponse])
def listar_veterinarios(request: Request, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    return db.query(models.Veterinario).all()
 
@app.delete("/veterinarios/{vet_id}")
def deletar_veterinario(request: Request, vet_id: int, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = db.get(models.Veterinario, vet_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Veterinário não encontrado")
    db.delete(obj); db.commit()
    return {"ok": True}
 
# ── Serviços ───────────────────────────────────────────
@app.post("/servicos/", response_model=schemas.ServicoResponse)
def criar_servico(request: Request, servico: schemas.ServicoCreate, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = models.Servico(**servico.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj
 
@app.get("/servicos/", response_model=list[schemas.ServicoResponse])
def listar_servicos(request: Request, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    return db.query(models.Servico).all()
 
@app.delete("/servicos/{servico_id}")
def deletar_servico(request: Request, servico_id: int, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = db.get(models.Servico, servico_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Serviço não encontrado")
    db.delete(obj); db.commit()
    return {"ok": True}
 
# ── Agendamentos ───────────────────────────────────────
@app.post("/agendamentos/", response_model=schemas.AgendamentoResponse)
def criar_agendamento(request: Request, agenda: schemas.AgendamentoCreate, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = models.Agendamento(**agenda.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    return obj
 
@app.get("/agendamentos/", response_model=list[schemas.AgendamentoResponse])
def listar_agendamentos(request: Request, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    return db.query(models.Agendamento).all()
 
@app.delete("/agendamentos/{agenda_id}")
def deletar_agendamento(request: Request, agenda_id: int, db: Session = Depends(get_db)):
    if not verificar_sessao(request):
        raise HTTPException(status_code=401, detail="Não autorizado")
    obj = db.get(models.Agendamento, agenda_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado")
    db.delete(obj); db.commit()
    return {"ok": True}
