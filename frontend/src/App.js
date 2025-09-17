import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import { Toaster, toast } from 'sonner';
import './App.css';

// Components
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Label } from './components/ui/label';
import { Separator } from './components/ui/separator';
import { Avatar, AvatarFallback, AvatarImage } from './components/ui/avatar';

// Icons
import { Search, Filter, Leaf, Users, ShieldCheck, Eye, EyeOff, Star, Clock, AlertTriangle, Utensils, ChefHat, Droplets, Heart } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = React.createContext();

function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchUserInfo();
    } else {
      setLoading(false);
    }
  }, []);

  const fetchUserInfo = async () => {
    try {
      const response = await axios.get(`${API}/auth/me`);
      setUser(response.data);
    } catch (error) {
      localStorage.removeItem('token');
      delete axios.defaults.headers.common['Authorization'];
    }
    setLoading(false);
  };

  const login = async (email, password) => {
    try {
      const response = await axios.post(`${API}/auth/login`, { email, password });
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      setUser(userData);
      
      toast.success('Welcome back!');
      return true;
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Login failed');
      return false;
    }
  };

  const register = async (email, password, role = 'member') => {
    try {
      const response = await axios.post(`${API}/auth/register`, { email, password, role });
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      setUser(userData);
      
      toast.success('Account created successfully!');
      return true;
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Registration failed');
      return false;
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
    setUser(null);
    toast.success('Logged out successfully');
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

// Auth Components
function AuthDialog({ open, onOpenChange }) {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const { login, register } = React.useContext(AuthContext);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    const success = isLogin 
      ? await login(email, password)
      : await register(email, password);
    
    if (success) {
      onOpenChange(false);
      setEmail('');
      setPassword('');
    }
    setLoading(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Leaf className="h-5 w-5 text-green-600" />
            {isLogin ? 'Welcome Back' : 'Join Our Community'}
          </DialogTitle>
          <DialogDescription>
            {isLogin 
              ? 'Sign in to access your personalized microgreens library'
              : 'Create an account to start your functional food journey'
            }
          </DialogDescription>
        </DialogHeader>
        
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
            />
          </div>
          
          <div className="space-y-2">
            <Label htmlFor="password">Password</Label>
            <div className="relative">
              <Input
                id="password"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                required
              />
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="absolute right-0 top-0 h-full px-3 hover:bg-transparent"
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </Button>
            </div>
          </div>
          
          <DialogFooter className="flex-col space-y-2">
            <Button type="submit" disabled={loading} className="w-full bg-green-600 hover:bg-green-700">
              {loading ? 'Please wait...' : (isLogin ? 'Sign In' : 'Create Account')}
            </Button>
            
            <Button
              type="button"
              variant="ghost"
              onClick={() => setIsLogin(!isLogin)}
              className="w-full"
            >
              {isLogin ? "Don't have an account? Sign up" : "Already have an account? Sign in"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

// Header Component
function Header() {
  const { user, logout } = React.useContext(AuthContext);
  const [authOpen, setAuthOpen] = useState(false);

  return (
    <header className="border-b border-green-100 bg-white/95 backdrop-blur-sm sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-3">
            <div className="bg-green-600 p-2 rounded-lg">
              <Leaf className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900">Exotic Microgreens</h1>
              <p className="text-sm text-gray-600">Functional Food Library</p>
            </div>
          </div>
          
          <nav className="flex items-center space-x-4">
            {user ? (
              <div className="flex items-center space-x-3">
                <Badge variant="outline" className="text-green-700 border-green-200">
                  {user.role}
                </Badge>
                <Avatar className="h-8 w-8">
                  <AvatarFallback className="bg-green-100 text-green-700">
                    {user.email[0].toUpperCase()}
                  </AvatarFallback>
                </Avatar>
                <Button variant="ghost" onClick={logout} size="sm">
                  Sign Out
                </Button>
              </div>
            ) : (
              <Button onClick={() => setAuthOpen(true)} className="bg-green-600 hover:bg-green-700">
                Sign In
              </Button>
            )}
          </nav>
        </div>
      </div>
      
      <AuthDialog open={authOpen} onOpenChange={setAuthOpen} />
    </header>
  );
}

// Microgreen Card Component
function MicrogreenCard({ microgreen, onClick }) {
  return (
    <Card className="group cursor-pointer hover:shadow-lg transition-all duration-300 hover:-translate-y-1 border-green-100 hover:border-green-200">
      <div className="relative overflow-hidden rounded-t-lg">
        <img
          src={microgreen.image_url}
          alt={microgreen.common_name}
          className="w-full h-48 object-cover group-hover:scale-105 transition-transform duration-300"
          onError={(e) => {
            e.target.src = 'https://images.unsplash.com/photo-1622463214111-b192a53371d2?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwxfHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85';
          }}
        />
        <div className="absolute top-3 right-3">
          <Badge className="bg-green-600 text-white">
            <Heart className="h-3 w-3 mr-1" />
            Functional
          </Badge>
        </div>
      </div>
      
      <CardHeader className="pb-3">
        <CardTitle className="text-lg text-green-900 group-hover:text-green-600 transition-colors">
          {microgreen.common_name}
        </CardTitle>
        <CardDescription className="text-sm text-gray-600 italic">
          {microgreen.scientific_name}
        </CardDescription>
      </CardHeader>
      
      <CardContent className="space-y-3">
        <p className="text-sm text-gray-700 line-clamp-3">
          {microgreen.description}
        </p>
        
        <div className="space-y-2">
          <div className="flex items-center gap-1 text-xs text-green-700">
            <Star className="h-3 w-3" />
            <span className="font-medium">Key Nutrients:</span>
          </div>
          <div className="flex flex-wrap gap-1">
            {microgreen.key_nutrients.slice(0, 3).map((nutrient) => (
              <Badge key={nutrient} variant="secondary" className="text-xs bg-green-50 text-green-700 hover:bg-green-100">
                {nutrient}
              </Badge>
            ))}
            {microgreen.key_nutrients.length > 3 && (
              <Badge variant="secondary" className="text-xs bg-gray-50 text-gray-600">
                +{microgreen.key_nutrients.length - 3} more
              </Badge>
            )}
          </div>
        </div>
        
        <div className="flex items-center justify-between text-xs text-gray-500">
          <div className="flex items-center gap-1">
            <Utensils className="h-3 w-3" />
            <span>{microgreen.forms_available.join(', ')}</span>
          </div>
          <div className="flex items-center gap-1">
            <Clock className="h-3 w-3" />
            <span>Fresh</span>
          </div>
        </div>
      </CardContent>
      
      <CardFooter className="pt-0">
        <Button 
          onClick={() => onClick(microgreen)} 
          className="w-full bg-green-600 hover:bg-green-700 text-white group-hover:bg-green-700"
        >
          Learn More
          <Leaf className="ml-2 h-4 w-4" />
        </Button>
      </CardFooter>
    </Card>
  );
}

// Microgreen Detail Modal
function MicrogreenDetail({ microgreen, open, onOpenChange }) {
  if (!microgreen) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <div className="flex items-start gap-4">
            <img
              src={microgreen.image_url}
              alt={microgreen.common_name}
              className="w-24 h-24 rounded-lg object-cover border-2 border-green-100"
              onError={(e) => {
                e.target.src = 'https://images.unsplash.com/photo-1622463214111-b192a53371d2?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1Nzh8MHwxfHNlYXJjaHwxfHxtaWNyb2dyZWVuc3xlbnwwfHx8fDE3NTczNDYzNTN8MA&ixlib=rb-4.1.0&q=85';
              }}
            />
            <div className="flex-1">
              <DialogTitle className="text-2xl text-green-900 mb-1">
                {microgreen.common_name}
              </DialogTitle>
              <DialogDescription className="text-base italic text-gray-600 mb-2">
                {microgreen.scientific_name}
              </DialogDescription>
              <div className="flex flex-wrap gap-1">
                {microgreen.tags.slice(0, 4).map((tag) => (
                  <Badge key={tag} variant="outline" className="text-xs border-green-200 text-green-700">
                    {tag}
                  </Badge>
                ))}
              </div>
            </div>
          </div>
        </DialogHeader>
        
        <div className="space-y-6">
          <div>
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Educational Overview</h3>
            <p className="text-gray-700 leading-relaxed">{microgreen.description}</p>
          </div>
          
          <Tabs defaultValue="nutrition" className="w-full">
            <TabsList className="grid w-full grid-cols-4">
              <TabsTrigger value="nutrition">Nutrition</TabsTrigger>
              <TabsTrigger value="preparation">Preparation</TabsTrigger>
              <TabsTrigger value="storage">Storage</TabsTrigger>
              <TabsTrigger value="safety">Safety</TabsTrigger>
            </TabsList>
            
            <TabsContent value="nutrition" className="space-y-4">
              <div>
                <h4 className="font-medium text-green-900 mb-3 flex items-center gap-2">
                  <Star className="h-4 w-4" />
                  Key Nutrients
                </h4>
                <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                  {microgreen.key_nutrients.map((nutrient) => (
                    <div key={nutrient} className="bg-green-50 p-3 rounded-lg border border-green-100">
                      <span className="text-sm font-medium text-green-800">{nutrient}</span>
                    </div>
                  ))}
                </div>
              </div>
              
              <div>
                <h4 className="font-medium text-green-900 mb-3">Flavor Profile</h4>
                <p className="text-sm text-gray-700 bg-gray-50 p-3 rounded-lg border">
                  {microgreen.flavor_notes}
                </p>
              </div>
            </TabsContent>
            
            <TabsContent value="preparation" className="space-y-4">
              <div>
                <h4 className="font-medium text-green-900 mb-3 flex items-center gap-2">
                  <ChefHat className="h-4 w-4" />
                  Preparation Tips
                </h4>
                <ul className="space-y-2">
                  {microgreen.preparation_tips.map((tip, index) => (
                    <li key={index} className="flex items-start gap-2 text-sm text-gray-700">
                      <div className="w-1.5 h-1.5 bg-green-600 rounded-full mt-2 flex-shrink-0"></div>
                      {tip}
                    </li>
                  ))}
                </ul>
              </div>
              
              <div>
                <h4 className="font-medium text-green-900 mb-3">Available Forms</h4>
                <div className="flex flex-wrap gap-2">
                  {microgreen.forms_available.map((form) => (
                    <Badge key={form} className="bg-blue-50 text-blue-700 border-blue-200">
                      {form}
                    </Badge>
                  ))}
                </div>
              </div>
            </TabsContent>
            
            <TabsContent value="storage" className="space-y-4">
              <div>
                <h4 className="font-medium text-green-900 mb-3 flex items-center gap-2">
                  <Droplets className="h-4 w-4" />
                  Storage Guidelines
                </h4>
                <ul className="space-y-2">
                  {microgreen.storage_tips.map((tip, index) => (
                    <li key={index} className="flex items-start gap-2 text-sm text-gray-700">
                      <div className="w-1.5 h-1.5 bg-blue-600 rounded-full mt-2 flex-shrink-0"></div>
                      {tip}
                    </li>
                  ))}
                </ul>
              </div>
            </TabsContent>
            
            <TabsContent value="safety" className="space-y-4">
              <div>
                <h4 className="font-medium text-green-900 mb-3 flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4" />
                  Safety Guidelines
                </h4>
                <ul className="space-y-2">
                  {microgreen.safety_guidelines.map((guideline, index) => (
                    <li key={index} className="flex items-start gap-2 text-sm text-gray-700">
                      <div className="w-1.5 h-1.5 bg-green-600 rounded-full mt-2 flex-shrink-0"></div>
                      {guideline}
                    </li>
                  ))}
                </ul>
              </div>
              
              {microgreen.allergens_warnings.length > 0 && (
                <div>
                  <h4 className="font-medium text-orange-900 mb-3 flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4" />
                    Allergen Information
                  </h4>
                  <ul className="space-y-2">
                    {microgreen.allergens_warnings.map((warning, index) => (
                      <li key={index} className="flex items-start gap-2 text-sm text-orange-700 bg-orange-50 p-2 rounded border border-orange-200">
                        <AlertTriangle className="h-3 w-3 mt-0.5 flex-shrink-0" />
                        {warning}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </TabsContent>
          </Tabs>
        </div>
      </DialogContent>
    </Dialog>
  );
}

// Main Library Component
function MicrogreensLibrary() {
  const [microgreens, setMicrogreens] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedNutrient, setSelectedNutrient] = useState('all');
  const [selectedUseCase, setSelectedUseCase] = useState('all');
  const [selectedMicrogreen, setSelectedMicrogreen] = useState(null);
  const [detailOpen, setDetailOpen] = useState(false);

  useEffect(() => {
    fetchMicrogreens();
  }, [searchTerm, selectedNutrient, selectedUseCase]);

  const fetchMicrogreens = async () => {
    try {
      const params = new URLSearchParams();
      if (searchTerm) params.append('search', searchTerm);
      if (selectedNutrient && selectedNutrient !== 'all') params.append('nutrient', selectedNutrient);
      if (selectedUseCase && selectedUseCase !== 'all') params.append('use_case', selectedUseCase);

      const response = await axios.get(`${API}/microgreens?${params.toString()}`);
      setMicrogreens(response.data);
    } catch (error) {
      toast.error('Failed to load microgreens');
      console.error('Error fetching microgreens:', error);
    }
    setLoading(false);
  };

  const handleMicrogreenClick = (microgreen) => {
    setSelectedMicrogreen(microgreen);
    setDetailOpen(true);
  };

  const clearFilters = () => {
    setSearchTerm('');
    setSelectedNutrient('all');
    setSelectedUseCase('all');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-green-50 via-white to-green-50">
      {/* Hero Section */}
      <div className="bg-white border-b border-green-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="text-center">
            <h1 className="text-4xl font-bold text-gray-900 mb-4">
              Functional Food Library
            </h1>
            <p className="text-xl text-gray-600 max-w-3xl mx-auto mb-8">
              Discover the educational benefits of exotic microgreens. Learn about nutrients, preparation methods, and safe usage guidelines for functional food integration.
            </p>
            
            {/* Search and Filters */}
            <div className="max-w-4xl mx-auto space-y-4">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-5 w-5" />
                <Input
                  type="text"
                  placeholder="Search microgreens by name or description..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10 h-12 text-lg border-green-200 focus:border-green-400 focus:ring-green-400"
                />
              </div>
              
              <div className="flex flex-wrap gap-4 justify-center">
                <Select value={selectedNutrient} onValueChange={setSelectedNutrient}>
                  <SelectTrigger className="w-48 border-green-200">
                    <SelectValue placeholder="Filter by nutrient" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All nutrients</SelectItem>
                    <SelectItem value="Vitamin C">Vitamin C</SelectItem>
                    <SelectItem value="Iron">Iron</SelectItem>
                    <SelectItem value="Sulforaphane">Sulforaphane</SelectItem>
                    <SelectItem value="Protein">Protein</SelectItem>
                    <SelectItem value="Antioxidants">Antioxidants</SelectItem>
                    <SelectItem value="Folate">Folate</SelectItem>
                  </SelectContent>
                </Select>
                
                <Select value={selectedUseCase} onValueChange={setSelectedUseCase}>
                  <SelectTrigger className="w-48 border-green-200">
                    <SelectValue placeholder="Filter by use case" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All use cases</SelectItem>
                    <SelectItem value="smoothies">Smoothies</SelectItem>
                    <SelectItem value="salads">Salads</SelectItem>
                    <SelectItem value="cooking">Cooking</SelectItem>
                    <SelectItem value="garnish">Garnish</SelectItem>
                    <SelectItem value="juicing">Juicing</SelectItem>
                  </SelectContent>
                </Select>
                
                {(searchTerm || (selectedNutrient && selectedNutrient !== 'all') || (selectedUseCase && selectedUseCase !== 'all')) && (
                  <Button variant="outline" onClick={clearFilters} className="border-green-200 text-green-700 hover:bg-green-50">
                    <Filter className="h-4 w-4 mr-2" />
                    Clear Filters
                  </Button>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Results Section */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {loading ? (
          <div className="flex justify-center items-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600"></div>
          </div>
        ) : (
          <>
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-2xl font-semibold text-gray-900">
                {microgreens.length} Microgreen{microgreens.length !== 1 ? 's' : ''} Found
              </h2>
              <div className="text-sm text-gray-600">
                Educational content • No medical claims
              </div>
            </div>
            
            {microgreens.length === 0 ? (
              <div className="text-center py-12">
                <Leaf className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-600 text-lg">No microgreens match your search criteria.</p>
                <Button variant="outline" onClick={clearFilters} className="mt-4">
                  Clear filters to see all microgreens
                </Button>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
                {microgreens.map((microgreen) => (
                  <MicrogreenCard
                    key={microgreen.id}
                    microgreen={microgreen}
                    onClick={handleMicrogreenClick}
                  />
                ))}
              </div>
            )}
          </>
        )}
      </div>
      
      <MicrogreenDetail
        microgreen={selectedMicrogreen}
        open={detailOpen}
        onOpenChange={setDetailOpen}
      />
    </div>
  );
}

// Admin Dashboard (placeholder)
function AdminDashboard() {
  const { user } = React.useContext(AuthContext);
  const [microgreensCount, setMicrogreensCount] = useState(0);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/microgreens`);
      setMicrogreensCount(response.data.length);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const seedData = async () => {
    try {
      await axios.post(`${API}/admin/seed-data`);
      toast.success('Database seeded successfully!');
      fetchStats();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to seed data');
    }
  };

  if (user?.role !== 'admin') {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <ShieldCheck className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Admin Access Required</h2>
          <p className="text-gray-600">You need admin privileges to access this area.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Admin Dashboard</h1>
          <p className="text-gray-600 mt-1">Manage your microgreens library</p>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Leaf className="h-5 w-5 text-green-600" />
                Microgreens
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-3xl font-bold text-green-600">{microgreensCount}</p>
              <p className="text-sm text-gray-600">Total varieties</p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Users className="h-5 w-5 text-blue-600" />
                Library Access
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-3xl font-bold text-blue-600">Open</p>
              <p className="text-sm text-gray-600">Guest browsing enabled</p>
            </CardContent>
          </Card>
          
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-purple-600" />
                Security
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-3xl font-bold text-purple-600">Active</p>
              <p className="text-sm text-gray-600">Auth & validation</p>
            </CardContent>
          </Card>
        </div>
        
        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
            <CardDescription>
              Manage your microgreens database
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between p-4 border border-gray-200 rounded-lg">
                <div>
                  <h3 className="font-medium">Seed Sample Data</h3>
                  <p className="text-sm text-gray-600">Add 10 sample microgreen profiles to the database</p>
                </div>
                <Button onClick={seedData} className="bg-green-600 hover:bg-green-700">
                  Seed Data
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

// Main App Component
function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="min-h-screen bg-white">
          <Header />
          <main>
            <Routes>
              <Route path="/" element={<MicrogreensLibrary />} />
              <Route path="/admin" element={<AdminDashboard />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
          <Toaster position="top-right" />
        </div>
      </Router>
    </AuthProvider>
  );
}

export default App;