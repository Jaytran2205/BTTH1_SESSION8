from fastapi import FastAPI, HTTPException, status, Request, Query
from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import Optional, Any, List

app = FastAPI(title="Logistics Management API")

class CreateShipment(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(gt=0)
    dispatch_date: date
    shift: str 

class CreateCarrier(BaseModel):
    code: str
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)
    status: str

class UpdateCarrier(BaseModel):
    name: Optional[str] = Field(None, min_length=3)
    max_weight_capacity: Optional[int] = Field(None, gt=0)
    status: Optional[str] = None

class BaseResponse(BaseModel):
    status_code: int
    message: str
    data: Optional[Any] = None
    error: Optional[str] = None
    time_stamp: str 
    path: str

def create_response(request: Request, status_code: int, message: str, data=None, error=None):
    return BaseResponse(
        status_code=status_code,
        message=message,
        data=data,
        error=error,
        time_stamp=datetime.now().isoformat(),
        path=request.url.path
    )

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": date(2026, 7, 1), 
        "shift": "MORNING"
    }
]

count_carriers = 4
count_shipments = 2

@app.post("/carriers", response_model=BaseResponse, status_code=status.HTTP_201_CREATED)
def create_carrier(request: Request, new_carrier: CreateCarrier):
    global count_carriers
    for carrier in carriers:
        if carrier["code"].upper() == new_carrier.code.upper():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Code phải mang giá trị duy nhất (unique), không được trùng lặp trong hệ thống."
            )
            
    carrier_data = {
        "id": count_carriers,
        "code": new_carrier.code,
        "name": new_carrier.name,
        "max_weight_capacity": new_carrier.max_weight_capacity,
        "status": new_carrier.status
    }
    carriers.append(carrier_data)
    count_carriers += 1
    return create_response(
        request=request,
        status_code=status.HTTP_201_CREATED,
        message="Thêm hãng vận chuyển thành công!",
        data=carrier_data
    )

@app.get("/carriers", response_model=BaseResponse)
def get_carriers(
    request: Request,
    keyword: Optional[str] = None,
    status_carrier: Optional[str] = None,
    min_weight: Optional[int] = None
):
    filter_carriers = carriers

    if keyword:
        kw = keyword.lower()
        filter_carriers = [
            c for c in filter_carriers if kw in c["name"].lower() or kw in c["code"].lower()
        ]
    
    if status_carrier:
        filter_carriers = [
            c for c in filter_carriers if status_carrier.upper() == c["status"].upper()
        ]

    if min_weight is not None:
        filter_carriers = [
            c for c in filter_carriers if c["max_weight_capacity"] >= min_weight
        ]

    return create_response(
        request=request,
        status_code=status.HTTP_200_OK,
        message="Lấy danh sách hãng vận chuyển thành công!",
        data=filter_carriers
    )

@app.get("/carriers/{carrier_id}", response_model=BaseResponse)
def get_carrier_by_id(request: Request, carrier_id: int): 
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            return create_response(
                request=request,
                status_code=status.HTTP_200_OK,
                message="Lấy thông tin hãng vận chuyển thành công!",
                data=carrier
            )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found"
    )

@app.put("/carriers/{carrier_id}", response_model=BaseResponse)
def update_carrier(request: Request, carrier_id: int, update_carrier_data: UpdateCarrier):
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            if update_carrier_data.name is not None:
                carrier["name"] = update_carrier_data.name
            if update_carrier_data.max_weight_capacity is not None:
                carrier["max_weight_capacity"] = update_carrier_data.max_weight_capacity
            if update_carrier_data.status is not None:
                carrier["status"] = update_carrier_data.status
                
            return create_response(
                request=request,
                status_code=status.HTTP_200_OK,
                message="Cập nhật hãng vận chuyển thành công!",
                data=carrier
            )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found",
    )

@app.delete("/carriers/{carrier_id}", response_model=BaseResponse)
def delete_carrier(request: Request, carrier_id: int):
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            carriers.remove(carrier)
            return create_response(
                request=request,
                status_code=status.HTTP_200_OK,
                message="Xóa hãng vận chuyển thành công!",
                data=carrier
            )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found",
    )

@app.post("/shipments", response_model=BaseResponse, status_code=status.HTTP_201_CREATED)
def create_shipment(request: Request, new_shipment: CreateShipment):
    global count_shipments
    
    target_carrier = None
    for carrier in carriers:
        if carrier["id"] == new_shipment.carrier_id:
            target_carrier = carrier
            break
            
    if not target_carrier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nhà vận chuyển không tồn tại trong hệ thống."
        )
        
    if target_carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Hãng vận chuyển này đang không hoạt động (Trạng thái hiện tại: {target_carrier['status']})."
        )
        
    if new_shipment.total_weight > target_carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tổng khối lượng ({new_shipment.total_weight}) vượt quá giới hạn xe cho phép ({target_carrier['max_weight_capacity']})."
        )
        
    for shipment in shipments:
        if (shipment["carrier_id"] == new_shipment.carrier_id and 
            shipment["dispatch_date"] == new_shipment.dispatch_date and 
            shipment["shift"].upper() == new_shipment.shift.upper()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Đối tác vận chuyển này đã có lịch điều phối vào ca và ngày này."
            )
            
    shipment_data = {
        "id": count_shipments,
        "carrier_id": new_shipment.carrier_id,
        "order_reference": new_shipment.order_reference,
        "total_weight": new_shipment.total_weight,
        "dispatch_date": new_shipment.dispatch_date,
        "shift": new_shipment.shift.upper()
    }
    shipments.append(shipment_data)
    count_shipments += 1
    
    return create_response(
        request=request,
        status_code=status.HTTP_201_CREATED,
        message="Khởi tạo chuyến hàng thành công!",
        data=shipment_data
    )

@app.get("/shipments", response_model=BaseResponse)
def get_shipments(request: Request):
    return create_response(
        request=request,
        status_code=status.HTTP_200_OK,
        message="Lấy toàn bộ danh sách các chuyến giao hàng thành công!",
        data=shipments
    )