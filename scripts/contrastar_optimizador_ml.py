import sys
sys.path.insert(0, '.')
import sklearn
from sklearn.linear_model import LogisticRegression
from ml.experimento_inundacion import cargar_filas_etiquetadas, _ajustar_preprocesamiento, _transformar, _entrenar_logistica_l2, _predecir_prob
from pathlib import Path
cols=['altitud_m','pobtot','vivpar_hab','vph_c_elec']
rows,_=cargar_filas_etiquetadas(Path(sys.argv[1]),'cve_mun','riesgo_inundacion_2014',cols)
print('scikit-learn',sklearn.__version__)
for mun in ['11007','11017']:
 train=[r for r in rows if r['cve_mun']!=mun]; test=[r for r in rows if r['cve_mun']==mun]
 cs,med,means,sd=_ajustar_preprocesamiento(train,cols)
 x,y=_transformar(train,cs,med,means,sd,'riesgo_inundacion_2014'); xt,yt=_transformar(test,cs,med,means,sd,'riesgo_inundacion_2014')
 ours=_entrenar_logistica_l2(x,y); ref=LogisticRegression(C=1.0,class_weight='balanced',solver='lbfgs',tol=1e-12,max_iter=10000).fit(x,y)
 b=[ref.intercept_[0],*ref.coef_[0]]; p=_predecir_prob(ours,xt); q=ref.predict_proba(xt)[:,1]
 print(mun,'coef_diff',max(abs(a-c) for a,c in zip(ours,b)),'prob_diff',max(abs(a-c) for a,c in zip(p,q)),'pred_diff',sum((a>=.5)!=(c>=.5) for a,c in zip(p,q)))
