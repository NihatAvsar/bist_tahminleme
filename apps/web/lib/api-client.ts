const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function readToken(name:string){
  if(typeof window==="undefined") return null;
  return localStorage.getItem(name);
}

function clearAuth(){
  if(typeof window==="undefined") return;
  localStorage.removeItem("bist_access_token");
  localStorage.removeItem("bist_refresh_token");
  localStorage.removeItem("bist_user");
}

export async function apiClient<T>(path:string, init?:RequestInit, retry=true):Promise<T>{
  const token=readToken("bist_access_token");
  const headers:Record<string,string>={"Content-Type":"application/json",...(init?.headers as Record<string,string>|undefined)};
  if(token) headers.Authorization=`Bearer ${token}`;
  const response=await fetch(`${API_URL}${path}`,{...init,headers,cache:"no-store"});
  if(response.status===401 && retry){
    const refresh=readToken("bist_refresh_token");
    if(refresh){
      const refreshed=await fetch(`${API_URL}/auth/refresh`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh_token:refresh})});
      if(refreshed.ok){
        const body=await refreshed.json();
        localStorage.setItem("bist_access_token",body.access_token);
        localStorage.setItem("bist_refresh_token",body.refresh_token);
        localStorage.setItem("bist_user",JSON.stringify(body.user));
        return apiClient<T>(path,init,false);
      }
    }
    clearAuth();
  }
  if(!response.ok){
    const body=await response.json().catch(()=>({}));
    throw new Error(body?.error?.message??body?.detail??"İstek tamamlanamadı");
  }
  return response.json() as Promise<T>;
}
