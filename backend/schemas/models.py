from pydantic import BaseModel, Field, model_validator

class Settings(BaseModel):
    red_m: float = Field(1.0, gt=0, le=50)
    yellow_m: float = Field(2.5, gt=0, le=50)
    confidence: float = Field(0.45, ge=0.1, le=0.95)
    speed_threshold: float = Field(0.15, ge=0.05, le=2)
    # focal em pixels dividida pelo maior lado do frame (0.87 ~ 60 graus de FOV)
    focal_ratio: float = Field(0.87, gt=0.2, le=5)

    @model_validator(mode="after")
    def check_order(self):
        if self.red_m >= self.yellow_m:
            raise ValueError("red_m deve ser menor que yellow_m")
        return self
