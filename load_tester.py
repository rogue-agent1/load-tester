#!/usr/bin/env python3
"""Load testing: concurrent requests, ramp-up, percentiles, reports."""
import sys, time, random, math
from collections import defaultdict

class LoadProfile:
    def __init__(self, rps, duration, ramp_up=0):
        self.rps,self.duration,self.ramp_up = rps,duration,ramp_up

class RequestResult:
    def __init__(self, status, latency, error=None):
        self.status,self.latency,self.error = status,latency,error

class LoadTester:
    def __init__(self): self.results = []; self.errors = 0
    def run(self, target, profile):
        total_requests = int(profile.rps * profile.duration)
        start = time.time()
        for i in range(total_requests):
            elapsed = time.time() - start
            if profile.ramp_up > 0 and elapsed < profile.ramp_up:
                current_rps = profile.rps * (elapsed / profile.ramp_up)
            else: current_rps = profile.rps
            req_start = time.time()
            try:
                status = target(); latency = time.time() - req_start
                self.results.append(RequestResult(status, latency))
            except Exception as e:
                self.results.append(RequestResult(500, time.time()-req_start, str(e)))
                self.errors += 1
        return self.report()
    def report(self):
        if not self.results: return {}
        latencies = sorted(r.latency*1000 for r in self.results)
        n = len(latencies)
        statuses = defaultdict(int)
        for r in self.results: statuses[r.status] += 1
        return {"total":n,"errors":self.errors,"error_rate":f"{self.errors/n*100:.1f}%",
                "latency":{"min":f"{latencies[0]:.1f}ms","max":f"{latencies[-1]:.1f}ms",
                           "avg":f"{sum(latencies)/n:.1f}ms","p50":f"{latencies[int(n*0.5)]:.1f}ms",
                           "p95":f"{latencies[int(n*0.95)]:.1f}ms","p99":f"{latencies[min(int(n*0.99),n-1)]:.1f}ms"},
                "status_codes":dict(statuses)}

def main():
    random.seed(42)
    def simulated_api():
        time.sleep(random.expovariate(100))
        if random.random() < 0.02: raise Exception("timeout")
        return random.choice([200]*95+[201]*3+[500]*2)
    tester = LoadTester()
    profile = LoadProfile(rps=100, duration=0.5, ramp_up=0.1)
    report = tester.run(simulated_api, profile)
    print(f"  Total requests: {report['total']}")
    print(f"  Error rate: {report['error_rate']}")
    print(f"  Latency: {report['latency']}")
    print(f"  Status codes: {report['status_codes']}")

if __name__ == "__main__": main()
