* Conservar todos los hogares. El usuario elige las entrevistas válidas.
version 17
args root
forvalues q=1/4 {
    enaho_find "`root'/trimestral/2025/t`q'" "enaho01-2025-100.dta"
    use conglome vivienda hogar mes ubigeo dominio estrato result factor using "`r(path)'", clear
    gen int anio = 2025
    gen byte trimestre = `q'
    isid conglome vivienda hogar, sort
    assert inrange(real(mes),3*`q'-2,3*`q')
    assert factor>0 & !missing(factor) if inlist(result,1,2)
    save "output/stata/hogares_2025_T`q'.dta", replace
}
