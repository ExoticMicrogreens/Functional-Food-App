from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta, timezone
import jwt
import bcrypt
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib
import secrets

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Exotic Microgreens API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer()
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_HOURS = 24

# Models
class UserRole(str):
    ADMIN = "admin"
    MEMBER = "member"
    GUEST = "guest"

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    hashed_password: str
    role: str = UserRole.MEMBER
    email_verified: bool = False
    mfa_enabled: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_login: Optional[datetime] = None

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: str = UserRole.MEMBER

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class EmailVerification(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    token: str
    expires_at: datetime
    verified: bool = False

class Microgreen(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    common_name: str
    scientific_name: str
    description: str
    key_nutrients: List[str]
    preparation_tips: List[str]
    safety_guidelines: List[str]
    storage_tips: List[str]
    flavor_notes: str
    forms_available: List[str]  # powder, capsule, fresh
    allergens_warnings: List[str]
    image_url: str
    tags: List[str]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class MicrogreenCreate(BaseModel):
    common_name: str
    scientific_name: str
    description: str
    key_nutrients: List[str]
    preparation_tips: List[str]
    safety_guidelines: List[str]
    storage_tips: List[str]
    flavor_notes: str
    forms_available: List[str]
    allergens_warnings: List[str]
    image_url: str
    tags: List[str]

class MicrogreenResponse(BaseModel):
    id: str
    common_name: str
    scientific_name: str
    description: str
    key_nutrients: List[str]
    preparation_tips: List[str]
    safety_guidelines: List[str]
    storage_tips: List[str]
    flavor_notes: str
    forms_available: List[str]
    allergens_warnings: List[str]
    image_url: str
    tags: List[str]
    created_at: datetime
    updated_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: dict

# Utility functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await db.users.find_one({"id": user_id})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        
        return User(**user)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_admin_user(current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

# Seed data
MICROGREENS_SEED_DATA = [
    {
        "common_name": "Sunflower Microgreens",
        "scientific_name": "Helianthus annuus",
        "description": "Nutty, crunchy microgreens rich in vitamins and minerals. These young sunflower shoots provide excellent nutritional density with a mild, pleasant flavor.",
        "key_nutrients": ["Vitamin E", "Folate", "Protein", "Healthy Fats", "Zinc"],
        "preparation_tips": ["Rinse gently before use", "Add raw to salads and sandwiches", "Can be lightly sautéed for 30 seconds", "Great as garnish"],
        "safety_guidelines": ["Consume within 3-5 days of harvest", "Store refrigerated", "Wash hands before handling"],
        "storage_tips": ["Keep in refrigerator at 35-40°F", "Store in breathable container", "Use within 7 days", "Keep dry"],
        "flavor_notes": "Mild, nutty flavor with a satisfying crunch",
        "forms_available": ["Fresh", "Dried", "Powder"],
        "allergens_warnings": ["May contain traces of sunflower allergens"],
        "image_url": "https://images.unsplash.com/photo-1535734668010-da0c7d3085f2?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHw0fHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85",
        "tags": ["nutty", "protein-rich", "smoothies", "salads", "vitamin-e"]
    },
    {
        "common_name": "Broccoli Microgreens",
        "scientific_name": "Brassica oleracea",
        "description": "Nutrient-dense microgreens from the brassica family, offering concentrated sulforaphane and vitamins. These microgreens provide functional benefits in a mild, versatile form.",
        "key_nutrients": ["Sulforaphane", "Vitamin C", "Vitamin K", "Folate", "Fiber"],
        "preparation_tips": ["Excellent raw in salads", "Add to smoothies", "Light steaming preserves nutrients", "Perfect for garnishing"],
        "safety_guidelines": ["Consume within 5-7 days", "Refrigerate promptly", "Avoid overcooking to preserve nutrients"],
        "storage_tips": ["Refrigerate at 32-35°F", "Store in perforated bags", "Keep away from moisture", "Use within 10 days"],
        "flavor_notes": "Mild broccoli flavor, slightly peppery",
        "forms_available": ["Fresh", "Freeze-dried", "Powder"],
        "allergens_warnings": ["Generally well-tolerated", "May cause gas in sensitive individuals"],
        "image_url": "https://images.unsplash.com/photo-1593850685398-e79bab596d1d?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwzfHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85",
        "tags": ["sulforaphane", "brassica", "vitamin-c", "smoothies", "salads", "cooking"]
    },
    {
        "common_name": "Red Clover Microgreens",
        "scientific_name": "Trifolium pratense",
        "description": "Delicate microgreens with a sweet, mild flavor. Red clover microgreens offer isoflavones and various nutrients in an easily digestible form.",
        "key_nutrients": ["Isoflavones", "Vitamin C", "Calcium", "Magnesium", "Protein"],
        "preparation_tips": ["Best consumed raw", "Ideal for salads and garnishes", "Can be juiced", "Mix into smoothies"],
        "safety_guidelines": ["Use within 3-5 days", "Keep refrigerated", "Pregnant women should consult healthcare provider"],
        "storage_tips": ["Store at 35-38°F", "Keep in ventilated container", "Avoid excess moisture", "Use promptly"],
        "flavor_notes": "Sweet, mild, and slightly nutty",
        "forms_available": ["Fresh", "Dried", "Powder"],
        "allergens_warnings": ["May interact with blood-thinning medications", "Consult healthcare provider if taking hormonal medications"],
        "image_url": "https://images.pexels.com/photos/3296644/pexels-photo-3296644.jpeg",
        "tags": ["isoflavones", "sweet", "calcium", "smoothies", "salads"]
    },
    {
        "common_name": "Alfalfa Microgreens",
        "scientific_name": "Medicago sativa",
        "description": "Classic microgreens with a fresh, clean taste. Alfalfa microgreens are versatile and nutrient-dense, perfect for adding texture and nutrition to various dishes.",
        "key_nutrients": ["Vitamin K", "Vitamin C", "Folate", "Manganese", "Protein"],
        "preparation_tips": ["Excellent raw in salads", "Great for sandwiches", "Add to wraps", "Perfect for garnishing"],
        "safety_guidelines": ["Consume within 5-7 days", "Store refrigerated", "Rinse before consumption"],
        "storage_tips": ["Keep at 35-40°F", "Store in breathable container", "Avoid washing until ready to use", "Use within 10 days"],
        "flavor_notes": "Fresh, mild, and slightly grassy",
        "forms_available": ["Fresh", "Dried", "Powder"],
        "allergens_warnings": ["Generally safe", "May cause bloating in some individuals"],
        "image_url": "https://images.pexels.com/photos/5966434/pexels-photo-5966434.jpeg",
        "tags": ["vitamin-k", "fresh", "classic", "salads", "sandwiches"]
    },
    {
        "common_name": "Purple Cabbage Microgreens",
        "scientific_name": "Brassica oleracea var. capitata",
        "description": "Vibrant purple microgreens packed with anthocyanins and nutrients. These colorful microgreens add visual appeal and nutritional value to any dish.",
        "key_nutrients": ["Anthocyanins", "Vitamin C", "Vitamin K", "Fiber", "Antioxidants"],
        "preparation_tips": ["Beautiful raw in salads", "Excellent for garnishing", "Add color to smoothie bowls", "Perfect for wraps"],
        "safety_guidelines": ["Use within 5-7 days", "Refrigerate promptly", "Handle gently to preserve color"],
        "storage_tips": ["Store at 32-35°F", "Keep in dark, cool place", "Use breathable storage", "Consume quickly for best color"],
        "flavor_notes": "Mild cabbage flavor with slight peppery notes",
        "forms_available": ["Fresh", "Freeze-dried"],
        "allergens_warnings": ["Generally well-tolerated", "May cause digestive sensitivity in some"],
        "image_url": "https://images.unsplash.com/photo-1536630596251-b12ba0d9f7d4?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwyfHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85",
        "tags": ["anthocyanins", "purple", "colorful", "antioxidants", "salads", "garnish"]
    },
    {
        "common_name": "Fenugreek Microgreens",
        "scientific_name": "Trigonella foenum-graecum",
        "description": "Aromatic microgreens with a unique maple-like fragrance. Fenugreek microgreens offer distinctive flavor compounds and functional nutrition benefits.",
        "key_nutrients": ["Fiber", "Protein", "Iron", "Magnesium", "Vitamins A, C"],
        "preparation_tips": ["Use sparingly due to strong flavor", "Great for Indian-inspired dishes", "Add to curries and stews", "Mix into salads in small amounts"],
        "safety_guidelines": ["Start with small amounts", "May affect blood sugar levels", "Pregnant women should avoid"],
        "storage_tips": ["Refrigerate at 35-38°F", "Store in airtight container", "Use within 5 days", "Keep dry"],
        "flavor_notes": "Distinctive maple-like aroma with slight bitterness",
        "forms_available": ["Fresh", "Dried", "Powder"],
        "allergens_warnings": ["May interact with diabetes medications", "Avoid during pregnancy", "May cause allergic reactions in sensitive individuals"],
        "image_url": "https://images.pexels.com/photos/3296644/pexels-photo-3296644.jpeg",
        "tags": ["maple-flavor", "aromatic", "fiber", "iron", "cooking", "indian-cuisine"]
    },
    {
        "common_name": "Pea Shoots",
        "scientific_name": "Pisum sativum",
        "description": "Sweet, tender microgreens with a fresh pea flavor. Pea shoots are among the most popular microgreens, offering excellent nutrition and versatility.",
        "key_nutrients": ["Protein", "Vitamin C", "Vitamin A", "Folate", "Iron"],
        "preparation_tips": ["Excellent raw or lightly cooked", "Perfect for stir-fries", "Great in salads", "Can be steamed briefly"],
        "safety_guidelines": ["Consume within 5-7 days", "Refrigerate promptly", "Generally very safe"],
        "storage_tips": ["Store at 35-40°F", "Keep in ventilated container", "Mist lightly if needed", "Use within 7-10 days"],
        "flavor_notes": "Sweet, fresh pea flavor with tender texture",
        "forms_available": ["Fresh", "Dried"],
        "allergens_warnings": ["Generally safe", "May cause reactions in those with pea allergies"],
        "image_url": "https://images.unsplash.com/photo-1622463214111-b192a53371d2?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwxfHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85",
        "tags": ["sweet", "protein", "vitamin-c", "pea-flavor", "stir-fry", "salads", "cooking"]
    },
    {
        "common_name": "Radish Microgreens",
        "scientific_name": "Raphanus sativus",
        "description": "Spicy, colorful microgreens that add a peppery kick to dishes. Radish microgreens provide concentrated nutrition and vibrant color with distinctive flavor.",
        "key_nutrients": ["Vitamin C", "Folate", "Vitamin B6", "Potassium", "Antioxidants"],
        "preparation_tips": ["Best used raw for maximum spice", "Great for salads and sandwiches", "Perfect garnish for soups", "Mix into wraps"],
        "safety_guidelines": ["Use within 5-7 days", "Start with small amounts if sensitive to spice", "Store refrigerated"],
        "storage_tips": ["Keep at 32-35°F", "Store in breathable container", "Avoid excess moisture", "Use within 7 days"],
        "flavor_notes": "Spicy, peppery with a satisfying crunch",
        "forms_available": ["Fresh", "Dried"],
        "allergens_warnings": ["May be too spicy for sensitive individuals", "Generally well-tolerated"],
        "image_url": "https://images.unsplash.com/photo-1536630596251-b12ba0d9f7d4?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwyfHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85",
        "tags": ["spicy", "peppery", "vitamin-c", "colorful", "salads", "garnish"]
    },
    {
        "common_name": "Kale Microgreens",
        "scientific_name": "Brassica oleracea var. acephala",
        "description": "Nutrient-dense microgreens from the superfood kale family. These young kale shoots provide concentrated nutrition in a more mild, palatable form than mature kale.",
        "key_nutrients": ["Vitamin K", "Vitamin C", "Vitamin A", "Calcium", "Iron"],
        "preparation_tips": ["Excellent raw in salads", "Perfect for smoothies", "Can be lightly sautéed", "Great for juicing"],
        "safety_guidelines": ["Use within 5-7 days", "Refrigerate promptly", "May interact with blood-thinning medications"],
        "storage_tips": ["Store at 32-35°F", "Keep in breathable bag", "Avoid washing until use", "Use within 10 days"],
        "flavor_notes": "Mild kale flavor, less bitter than mature leaves",
        "forms_available": ["Fresh", "Freeze-dried", "Powder"],
        "allergens_warnings": ["May affect those on blood thinners", "Generally well-tolerated"],
        "image_url": "https://images.unsplash.com/photo-1593850685398-e79bab596d1d?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwzfHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85",
        "tags": ["superfood", "vitamin-k", "calcium", "iron", "smoothies", "salads", "juicing"]
    },
    {
        "common_name": "Amaranth Microgreens",
        "scientific_name": "Amaranthus spp.",
        "description": "Colorful, nutrient-rich microgreens with vibrant stems. Amaranth microgreens offer complete proteins and striking visual appeal for culinary applications.",
        "key_nutrients": ["Complete Protein", "Iron", "Calcium", "Vitamin A", "Antioxidants"],
        "preparation_tips": ["Beautiful as garnish", "Excellent raw in salads", "Add to smoothie bowls", "Perfect for wraps"],
        "safety_guidelines": ["Use within 5-7 days", "Handle gently to preserve appearance", "Store refrigerated"],
        "storage_tips": ["Keep at 35-38°F", "Store in ventilated container", "Avoid crushing stems", "Use within 7 days"],
        "flavor_notes": "Mild, slightly sweet with earthy undertones",
        "forms_available": ["Fresh", "Dried"],
        "allergens_warnings": ["Generally safe", "May cause reactions in those sensitive to amaranth"],
        "image_url": "https://images.unsplash.com/photo-1535734668010-da0c7d3085f2?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHw0fHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85",
        "tags": ["complete-protein", "colorful", "iron", "calcium", "garnish", "smoothie-bowls"]
    }
]

# Authentication routes
@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password
    hashed_password = hash_password(user_data.password)
    
    # Create user
    user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        role=user_data.role
    )
    
    # Save to database
    await db.users.insert_one(user.dict())
    
    # Create access token
    access_token = create_access_token({"sub": user.id, "email": user.email})
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user={"id": user.id, "email": user.email, "role": user.role, "email_verified": user.email_verified}
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    # Find user
    user_doc = await db.users.find_one({"email": user_data.email})
    if not user_doc:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    user = User(**user_doc)
    
    # Verify password
    if not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Update last login
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"last_login": datetime.now(timezone.utc)}}
    )
    
    # Create access token
    access_token = create_access_token({"sub": user.id, "email": user.email})
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user={"id": user.id, "email": user.email, "role": user.role, "email_verified": user.email_verified}
    )

@api_router.get("/auth/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return {"id": current_user.id, "email": current_user.email, "role": current_user.role, "email_verified": current_user.email_verified}

# Microgreens routes
@api_router.get("/microgreens", response_model=List[MicrogreenResponse])
async def get_microgreens(
    search: Optional[str] = None,
    nutrient: Optional[str] = None,
    use_case: Optional[str] = None,
    limit: int = 50
):
    query = {}
    
    if search:
        query["$or"] = [
            {"common_name": {"$regex": search, "$options": "i"}},
            {"scientific_name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]
    
    if nutrient:
        query["key_nutrients"] = {"$regex": nutrient, "$options": "i"}
    
    if use_case:
        query["tags"] = {"$regex": use_case, "$options": "i"}
    
    microgreens = await db.microgreens.find(query).limit(limit).to_list(limit)
    return [MicrogreenResponse(**mg) for mg in microgreens]

@api_router.get("/microgreens/{microgreen_id}", response_model=MicrogreenResponse)
async def get_microgreen(microgreen_id: str):
    microgreen = await db.microgreens.find_one({"id": microgreen_id})
    if not microgreen:
        raise HTTPException(status_code=404, detail="Microgreen not found")
    return MicrogreenResponse(**microgreen)

# Admin routes
@api_router.post("/admin/microgreens", response_model=MicrogreenResponse)
async def create_microgreen(microgreen_data: MicrogreenCreate, admin_user: User = Depends(get_admin_user)):
    microgreen = Microgreen(**microgreen_data.dict())
    await db.microgreens.insert_one(microgreen.dict())
    return MicrogreenResponse(**microgreen.dict())

@api_router.put("/admin/microgreens/{microgreen_id}", response_model=MicrogreenResponse)
async def update_microgreen(microgreen_id: str, microgreen_data: MicrogreenCreate, admin_user: User = Depends(get_admin_user)):
    microgreen = await db.microgreens.find_one({"id": microgreen_id})
    if not microgreen:
        raise HTTPException(status_code=404, detail="Microgreen not found")
    
    update_data = microgreen_data.dict()
    update_data["updated_at"] = datetime.now(timezone.utc)
    
    await db.microgreens.update_one({"id": microgreen_id}, {"$set": update_data})
    
    updated_microgreen = await db.microgreens.find_one({"id": microgreen_id})
    return MicrogreenResponse(**updated_microgreen)

@api_router.delete("/admin/microgreens/{microgreen_id}")
async def delete_microgreen(microgreen_id: str, admin_user: User = Depends(get_admin_user)):
    result = await db.microgreens.delete_one({"id": microgreen_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Microgreen not found")
    return {"message": "Microgreen deleted successfully"}

# Seed data endpoint
@api_router.post("/admin/seed-data")
async def seed_microgreens_data(admin_user: User = Depends(get_admin_user)):
    # Check if data already exists
    existing_count = await db.microgreens.count_documents({})
    if existing_count > 0:
        return {"message": f"Database already contains {existing_count} microgreens"}
    
    # Insert seed data
    microgreens_to_insert = []
    for seed_data in MICROGREENS_SEED_DATA:
        microgreen = Microgreen(**seed_data)
        microgreens_to_insert.append(microgreen.dict())
    
    await db.microgreens.insert_many(microgreens_to_insert)
    
    return {"message": f"Successfully seeded {len(microgreens_to_insert)} microgreens"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()