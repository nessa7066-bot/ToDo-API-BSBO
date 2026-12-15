from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_db
from models.user import User, UserRole
from models.task import Task
from schemas_auth import UserCreate, UserResponse, Token, PasswordChange
from auth_utils import verify_password, get_password_hash, create_access_token
from dependencies import get_current_user, get_current_admin

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where((User.email == user_data.email) | (User.nickname == user_data.nickname)))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Пользователь с таким email или nickname уже существует")

    new_user = User(
        nickname=user_data.nickname,
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        role=UserRole.USER,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user

@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    access_token = create_access_token(data={"sub": str(user.id), "role": user.role.value})
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

# Самостоятельно №1: Смена пароля
@router.patch("/change-password")
async def change_password(data: PasswordChange, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not verify_password(data.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Неверный текущий пароль")
    current_user.hashed_password = get_password_hash(data.new_password)
    await db.commit()
    return {"message": "Пароль успешно изменён"}

# Самостоятельно №2: Список пользователей с количеством задач (только для admin)
@router.get("/admin/users")
async def get_all_users_admin(admin: User = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    stmt = (
        select(User.id, User.nickname, User.email, User.role, func.count(Task.id).label("tasks_count"))
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
    )
    result = await db.execute(stmt)
    return [
        {"id": r.id, "nickname": r.nickname, "email": r.email, "role": r.role, "tasks_count": r.tasks_count}
        for r in result.all()
    ]
