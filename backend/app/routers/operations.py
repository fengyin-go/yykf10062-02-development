"""合同批次、纠错与规则验证的业务入口。"""
from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.services import qualification, dispatch

router = APIRouter(prefix='/api/operations', tags=['合同办理'])


class Corpus(BaseModel):
    version: str = Field(min_length=1)
    samples: list[int] = Field(min_length=1)


class Evaluation(BaseModel):
    corpus: int
    cases: list[int] = Field(min_length=1)
    name: str = Field(min_length=1)


class Release(BaseModel):
    model: int
    threshold: int
    reviewer: str = Field(min_length=1)


@router.post('/corpus')
def corpus(data: Corpus):
    return qualification.build_corpus(data.version, data.samples)


@router.post('/evaluate')
def evaluate(data: Evaluation):
    return qualification.evaluate(data.corpus, data.cases, data.name)


@router.post('/release')
def release(data: Release):
    return qualification.recommend_release(data.model, data.threshold, data.reviewer)


@router.post('/batch/{batch_id}')
def batch(batch_id: int):
    return dispatch.execute_batch(batch_id)


@router.post('/report/{batch_id}')
def report(batch_id: int):
    return dispatch.issue_report(batch_id)


@router.post('/transfer/{handover_id}')
def transfer(handover_id: int):
    return dispatch.transfer(handover_id)


@router.post('/correct/{correction_id}')
def correct(correction_id: int):
    return dispatch.apply_correction(correction_id)
