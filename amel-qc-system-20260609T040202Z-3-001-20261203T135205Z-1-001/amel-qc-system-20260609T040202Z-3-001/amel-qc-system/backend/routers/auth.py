from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.orm import Session

from core.database import get_db, User
from core.security import (
    verify_password,
    hash_password,
    create_access_token,
    verify_token,
)
from models.schemas import (
    LoginRequest,
    LoginResponse,
    UserResponse,
    UserCreate,
    ActionMessage,
)

router = APIRouter(prefix="/api/auth", tags=["Autentikasi & Pengguna"])


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> User:
    """Dependency to extract and verify logged in user from Authorization header."""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token otentikasi tidak ditemukan. Silakan login terlebih dahulu."
        )

    parts = authorization.split(" ")
    token = parts[1] if len(parts) == 2 and parts[0].lower() == "bearer" else authorization

    payload = verify_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesi login tidak valid atau telah berakhir. Silakan login kembali."
        )

    user = db.query(User).filter(User.id == payload.get("sub")).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Pengguna tidak ditemukan."
        )

    return user


@router.post("/login", response_model=LoginResponse)
def login(creds: LoginRequest, db: Session = Depends(get_db)):
    """Login dengan username dan password."""
    user = db.query(User).filter(User.username == creds.username.strip().lower()).first()
    if not user or not verify_password(creds.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username atau password salah."
        )

    token = create_access_token(user.id, user.username, user.role)
    return LoginResponse(
        token=token,
        user=UserResponse(
            id=user.id,
            username=user.username,
            full_name=user.full_name,
            role=user.role,
            created_at=user.created_at,
        )
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Ambil data profil pengguna yang sedang login."""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        full_name=current_user.full_name,
        role=current_user.role,
        created_at=current_user.created_at,
    )


@router.post("/logout")
def logout():
    """Logout pengguna (stateless confirmation)."""
    return {"message": "Berhasil logout."}


@router.get("/users", response_model=List[UserResponse])
def get_users(db: Session = Depends(get_db)):
    """Ambil daftar semua pengguna terdaftar."""
    users = db.query(User).order_by(User.id.asc()).all()
    return [
        UserResponse(
            id=u.id,
            username=u.username,
            full_name=u.full_name,
            role=u.role,
            created_at=u.created_at,
        )
        for u in users
    ]


@router.post("/users", response_model=UserResponse)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """Tambah pengguna baru (Admin atau Operator)."""
    username_clean = user_data.username.strip().lower()
    if len(username_clean) < 3:
        raise HTTPException(status_code=400, detail="Username minimal 3 karakter.")
    if len(user_data.password) < 4:
        raise HTTPException(status_code=400, detail="Password minimal 4 karakter.")

    existing = db.query(User).filter(User.username == username_clean).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Username '{username_clean}' sudah digunakan.")

    new_user = User(
        username=username_clean,
        password_hash=hash_password(user_data.password),
        full_name=user_data.full_name.strip(),
        role=user_data.role if user_data.role in ["admin", "operator"] else "operator",
        created_at=datetime.utcnow(),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return UserResponse(
        id=new_user.id,
        username=new_user.username,
        full_name=new_user.full_name,
        role=new_user.role,
        created_at=new_user.created_at,
    )


@router.delete("/users/{user_id}", response_model=ActionMessage)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Hapus akun pengguna berdasarkan ID."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan.")

    # Guard: jangan biarkan hapus admin utama
    if user.username == "admin":
        raise HTTPException(status_code=400, detail="Akun administrator utama tidak dapat dihapus.")

    db.delete(user)
    db.commit()

    return ActionMessage(message=f"Pengguna '{user.username}' berhasil dihapus.")
