"""Serve validated employee CRUD through FastAPI and an async PyMongo client."""

from contextlib import asynccontextmanager
from typing import Annotated

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError, PyMongoError

if __package__:
    from .common import database_name, make_async_client
else:
    from common import database_name, make_async_client


class Employee(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    identity: str = Field(min_length=1, max_length=64)
    fullname: str = Field(min_length=1, max_length=120)
    salary: int = Field(default=100_000, ge=0, strict=True, description="Minor units")
    iban: str | None = None
    fulltime: bool = False
    photo: str | None = None
    department: str | None = None

    def document(self) -> dict:
        # Pydantic treats leading-underscore attributes as private.
        return {"_id": self.identity, **self.model_dump(exclude={"identity"})}


def employee_from_document(document: dict) -> Employee:
    return Employee(identity=document["_id"],
                    **{key: value for key, value in document.items() if key != "_id"})


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with make_async_client() as client:
        await client.admin.command("ping")
        app.state.employees = client[database_name()]["employees"]
        yield  # The context manager closes the connection pool on every exit.


def employees_collection(request: Request) -> AsyncCollection:
    return request.app.state.employees


Employees = Annotated[AsyncCollection, Depends(employees_collection)]
app = FastAPI(title="Module 07: Employees", lifespan=lifespan)
PREFIX = "/hr/api/v1/employees"


@app.exception_handler(PyMongoError)
async def database_error(request: Request, exc: PyMongoError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.get(PREFIX + "/{identity}", response_model=Employee)
async def get_employee(identity: str, employees: Employees) -> Employee:
    document = await employees.find_one({"_id": identity})
    if document is None:
        raise HTTPException(404, "Employee not found")
    return employee_from_document(document)


@app.get(PREFIX, response_model=list[Employee])
async def list_employees(
    employees: Employees,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[Employee]:
    cursor = employees.find().sort("_id", 1).skip(skip).limit(limit)
    return [employee_from_document(document) async for document in cursor]


@app.post(PREFIX, response_model=Employee, status_code=201)
async def hire_employee(employee: Employee, employees: Employees) -> Employee:
    try:
        await employees.insert_one(employee.document())
    except DuplicateKeyError:
        raise HTTPException(409, "Employee already exists") from None
    return employee


@app.put(PREFIX + "/{identity}", response_model=Employee)
async def replace_employee(
    identity: str, employee: Employee, employees: Employees
) -> Employee:
    if identity != employee.identity:
        raise HTTPException(400, "Identity cannot change")
    result = await employees.replace_one({"_id": identity}, employee.document())
    if result.matched_count == 0:
        raise HTTPException(404, "Employee not found")
    return employee


@app.delete(PREFIX + "/{identity}", response_model=Employee)
async def fire_employee(identity: str, employees: Employees) -> Employee:
    document = await employees.find_one_and_delete({"_id": identity})
    if document is None:
        raise HTTPException(404, "Employee not found")
    return employee_from_document(document)


def main() -> None:
    uvicorn.run(app, port=8100, host="127.0.0.1")


if __name__ == "__main__":
    main()
