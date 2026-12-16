Project Governance & Team Ownership Charter

Program: LogicVeda Data Engineering Internship
Client: Yamuna Cold Storage and Agro Pvt. Ltd.
Project Objective: Evaluate the financial viability of potato procurement and cold storage operations based on historical ledger records and Agmarknet mandi price trends.



 1. Core Area Ownership Matrix

Each core technical module has one designated primary owner accountable for architecture, coordination, and final presentation, while sprint tasks are executed collaboratively across the team.

Workstream Area            Primary Owner                 Core Responsibilities                              Deliverables & Tech Stack 
________________________               _____________________                 ______________________________________           ___________________________________________________
Loading                                            Kushagra Tyagi                 Ingestion of 12 monthly ledger             Python 3.11+, DuckDB, Polars / Pandas
                                                                                                                              files, schema standardization,
                                                                                                                               unit conversion, and PII
                                                                                                                             anonymization (F001 mapping) 
________________________               _____________________                _______________________________________           ____________________________________________________
 Validation                                    Simran Kumari                Automated schema & column                         Pandera / Great Expectations, Validation Logs 
                                                                                                                           validation rules, duplicate/anomaly
                                                                                                                           detection, and run-log auditing 

____________________           ___________________        _______________________________            _____________________________________________
Market data                              Chirag Vijay Patel        Agmarknet mandi price extraction,                 Agmarknet Public Data, DuckDB SQL, Checksums 
                                                                                                                           data source provenance, missing-day
                                                                                                                          tracking, and DuckDB analytical tables  

____________________           ___________________        _________________________________          ___________________________________________
Dashboard                                  Durgesh Kumar            Interactive client dashboard, BRD KPI             Streamlit, Findings Report, v1.0.0 Release
                                                                                                                          computation, executive findings report,
                                                                                                                           and final release packaging 


 2. Project Mentorship & Review

Project Mentor : Chandan Mishra 
      Role: Technical guidance, BRD & design document review, code quality feedback, and milestone sign-off.

 3. Collaborative Execution Workflow (Weeks 2-4)

1. Single-Owner Accountability:
                         Each primary owner leads their respective workstream and presents its end-to-end design during reviews.
2. Distributed Sprint Executed("Take It" Model):
                           Across Week 2, Week 3, and Week 4, individual tasks are claimed and completed collaboratively by all four members using the Take it flow.
3. Quality & Audit Standards:
                            All files, notes, and logs stay updated in the shared GitHub repository.

