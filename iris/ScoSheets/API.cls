Class ScoSheets.API Extends %CSP.REST
{
XData UrlMap
{
<Routes>
<Route Url="/rank" Method="POST" Call="Rank"/>
</Routes>
}

ClassMethod Rank() As %Status
{
    set %response.ContentType="application/json"
    write ##class(ScoSheets.Capacity).Rank(%request.Content.Read(4096))
    quit $$$OK
}

ClassMethod Web() As %Status
{
    new $namespace
    zn "%SYS"
    set app("NameSpace")="SC",app("DispatchClass")="ScoSheets.API",app("AutheEnabled")=32,app("Enabled")=1
    if ##class(Security.Applications).Exists("/sheets") quit ##class(Security.Applications).Modify("/sheets",.app)
    quit ##class(Security.Applications).Create("/sheets",.app)
}
}
