"""Acceptance harness: replay the architect for the three recorded plans.

The CLI prints the planner's raw response but never the architect's, so this
harness feeds the same recorded planner JSON back through validate_plan() and a
fresh ArchitectureAgent call, printing the raw architect response. It is a test
artifact only; no project source is imported with modifications.
"""

import json

from agents.architecture import ArchitectureAgent
from core.project_contract import validate_plan

CASES = {
    "shopping": {
        "request": "Create a shopping website with a Django REST API and a React frontend where customers browse products grouped by category, add products to a cart, and place orders.",
        "planner": {
            "project_name": "Django-React Shopping Site",
            "project_type": "full_stack",
            "description": "A shopping website where customers can browse products grouped by category, add products to a cart, and place orders using a Django REST API backend and a React frontend.",
            "backend_tasks": [
                "Set up a new Django project and configure settings for REST framework",
                "Create Django apps: products, cart, orders",
                "Define models: Category, Product, Cart, CartItem, Order, OrderItem",
                "Create serializers for all models",
                "Implement viewsets and API endpoints for categories, products, cart operations, and order placement",
                "Configure URL routing for the API",
                "Add authentication (token or session) for order placement",
                "Set up drf-yasg to generate Swagger/OpenAPI documentation",
                "Create a Postman collection documenting all API endpoints",
                "Write unit tests for API views and serializers",
            ],
            "frontend_tasks": [
                "Initialize a new React application with Create React App",
                "Set up React Router for navigation between category list, product list, product detail, cart, and checkout pages",
                "Create components: CategoryList, ProductList, ProductDetail, Cart, Checkout",
                "Implement state management for cart using React Context API",
                "Use Axios to consume the Django REST API endpoints for product browsing, cart manipulation, and order placement",
                "Handle API responses and display loading states and error messages",
                "Style components with CSS or a UI library (e.g., Material-UI) to provide a user-friendly interface",
                "Implement form validation for checkout details",
                "Test frontend components and integration with the backend API",
            ],
        },
    },
    "notes": {
        "request": "Create a notes management application with a Django REST API and a React frontend where users can create, edit, and delete notes with a title and content.",
        "planner": {
            "project_name": "Notes Management App",
            "project_type": "full_stack",
            "description": "A web application that allows users to create, edit, and delete notes with a title and content, built with a Django REST API backend and a React frontend.",
            "backend_tasks": [
                "Create a new Django project and configure settings",
                "Create a Django app named 'notes'",
                "Define a Note model with fields: title (CharField) and content (TextField)",
                "Create a NoteSerializer using Django REST Framework",
                "Implement a NoteViewSet with list, create, retrieve, update, and destroy actions",
                "Set up URL routing with a DefaultRouter for the NoteViewSet",
                "Configure Django REST Framework settings for authentication and permissions (optional)",
                "Write unit tests for the Note API endpoints",
                "Set up database migrations and apply them",
            ],
            "frontend_tasks": [
                "Initialize a new React project using Create React App",
                "Install Axios for HTTP requests",
                "Create a NotesList component to display all notes",
                "Create a NoteForm component for creating and editing notes",
                "Implement CRUD operations in the frontend using Axios to call the Django API",
                "Set up React Router for navigation between list, create, and edit views",
                "Add basic styling with CSS or a UI library (e.g., Bootstrap)",
                "Implement form validation and error handling",
                "Write unit tests for React components using Jest and React Testing Library",
            ],
        },
    },
    "inventory": {
        "request": "Create an inventory management application with a Django REST API and a React frontend that tracks products, stock quantities, and stock movements.",
        "planner": {
            "project_name": "Inventory Management System",
            "project_type": "full_stack",
            "description": "A web application that tracks products, their stock quantities, and stock movements using a Django REST API backend and a React frontend.",
            "backend_tasks": [
                "Create Django project and app",
                "Define Product model with fields: name, sku, description, price, and current_stock",
                "Define StockMovement model with fields: product (FK), quantity_change, movement_type (IN/OUT), timestamp, and optional notes",
                "Create serializers for Product and StockMovement",
                "Implement viewsets for Product and StockMovement with CRUD operations",
                "Add custom action to update product stock based on StockMovement",
                "Configure URL routing for API endpoints",
                "Set up authentication (token or session) for API access",
                "Write unit tests for models, serializers, and viewsets",
                "Generate API documentation using Swagger/OpenAPI",
                "Create database migrations and apply them",
            ],
            "frontend_tasks": [
                "Initialize React application with Create React App",
                "Set up routing with React Router for product list, product detail, and stock movement pages",
                "Create ProductList component to display all products and their current stock",
                "Create ProductDetail component to show product details and related stock movements",
                "Create StockMovementForm component to record new stock movements (IN/OUT)",
                "Implement API service layer to interact with Django REST endpoints",
                "Manage application state with Context API or Redux for product and movement data",
                "Add form validation and error handling for user inputs",
                "Style components using CSS modules or a UI library (e.g., Material-UI)",
                "Write unit tests for React components and API service functions",
            ],
        },
    },
}


def run(key):
    case = CASES[key]
    plan = validate_plan(case["planner"], case["request"])
    print(f"\n################ {key} ################")
    print("=== VALIDATED PLAN (deterministic fields applied) ===")
    print(json.dumps(plan, indent=2))

    agent = ArchitectureAgent()
    original_chat = agent.ai.chat

    def chat_with_capture(system_prompt, user_prompt, **kwargs):
        response = original_chat(system_prompt, user_prompt, **kwargs)
        print("=== ARCHITECT RAW RESPONSE ===")
        print(response)
        print("=== END ARCHITECT RAW RESPONSE ===")
        return response

    agent.ai.chat = chat_with_capture
    architecture = agent.design(plan)
    print("=== VALIDATED ARCHITECTURE ===")
    print(json.dumps(architecture, indent=2))


if __name__ == "__main__":
    for case_key in CASES:
        run(case_key)
