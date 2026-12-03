/* dicomtagcompare 0.1.0 for dicommunication. Built by build.mjs; do not edit. */
(()=>{function Ie(e,n){return e.map(a=>a[0]in n?[a[0],a[1],a[2],n[a[0]]]:a)}function Nn(e){return e.map(([n,t,a,x])=>`(${n.replace(",",", ")}) ${t.padEnd(42)} ${a}: '${x}'`).join(`
`)}function Ne(e){return e.map(([n,t,a,x])=>{let i=t.replace(/[^A-Za-z0-9]/g,"");return`(${n.toLowerCase()}) ${a} [${x}]`.padEnd(54)+`# ${String(x.length).padStart(3)}, 1 ${i}`}).join(`
`)}function Je(e){return e.map(([,n,,t])=>`${n.replace(/[^A-Za-z0-9]/g,"")}: ${t}`).join(`
`)}function en(e){let n=t=>/[",\n]/.test(t)?`"${t.replace(/"/g,'""')}"`:t;return["Tag,Attribute,VR,Value",...e.map(([t,a,x,i])=>`"${t}",${n(a)},${x},${n(i)}`)].join(`
`)}var $0=new Set(["US","UL","SS","SL","IS","DS","FL","FD"]);function bn(e){let n={};for(let[t,,a,x]of e){let u=(x===""?[]:x.split("\\")).map(r=>a==="PN"?{Alphabetic:r}:$0.has(a)&&r.trim()!==""&&!Number.isNaN(Number(r))?Number(r):r);n[t.replace(",","")]=u.length?{vr:a,Value:u}:{vr:a}}return JSON.stringify(n,null,2)}var nn=["d","UCUM","days"],wn=["mm","UCUM","millimeter"],tn=["g","UCUM","g"],an=["percentile","UCUM","percentile"],N=(e,n,t,a)=>({rel:"CONTAINS",type:"NUM",name:e,value:String(n),unit:t,children:a}),be=(e,n,t="CONTAINS")=>({rel:t,type:"TEXT",name:e,value:n}),xn=(e,n)=>({rel:"CONTAINS",type:"DATE",name:e,value:n}),Bn=(e,n,t="CONTAINS")=>({rel:t,type:"UIDREF",name:e,value:n}),ne=(e,n,t="CONTAINS")=>({rel:t,type:"CONTAINER",name:e,children:n}),Ze=(e,n)=>({rel:"HAS OBS CONTEXT",type:"CODE",name:e,code:n}),kn=(e,n,t="CONTAINS")=>({rel:t,type:"CODE",name:e,code:n}),rn=(e,n,t="HAS CONCEPT MOD")=>({rel:t,type:"CODE",name:e,code:n});function we(e="Doe^Jane",n="19900101"){return[Ze(["121005","DCM","Observer Type"],["121006","DCM","Person"]),{rel:"HAS OBS CONTEXT",type:"PNAME",name:["121008","DCM","Person Observer Name"],value:"Test^Operator"},Ze(["121024","DCM","Subject Class"],["121025","DCM","Patient"]),{rel:"HAS OBS CONTEXT",type:"PNAME",name:["121029","DCM","Subject Name"],value:e},{rel:"HAS OBS CONTEXT",type:"DATE",name:["121031","DCM","Subject Birth Date"],value:n},Ze(["121032","DCM","Subject Sex"],["F","DCM","Female"])]}function Be(e,n,t){let a=[],x=(S,c,m,d,l="")=>a.push(`${"   ".repeat(S)}(${c})	${m}	${d}	1	${l.length}	${l}`),i=(S,c,m)=>a.push(`${"   ".repeat(S)}(${c})	${m}		1	0	`),u=(S,c,m,[d,l,p])=>{x(S,c,m,"SQ"),i(S+1,"FFFE,E000","Item"),x(S+2,"0008,0100","Code Value","SH",d),x(S+2,"0008,0102","Coding Scheme Designator","SH",l),x(S+2,"0008,0104","Code Meaning","LO",p),i(S+1,"FFFE,E00D","Item Delimitation Item"),i(S,"FFFE,E0DD","Sequence Delimitation Item")},r=(S,c)=>{if(i(S,"FFFE,E000","Item"),x(S+1,"0040,A010","Relationship Type","CS",c.rel),x(S+1,"0040,A040","Value Type","CS",c.type),u(S+1,"0040,A043","Concept Name Code Sequence",c.name),c.type==="TEXT"&&x(S+1,"0040,A160","Text Value","UT",c.value??""),c.type==="DATE"&&x(S+1,"0040,A121","Date","DA",c.value??""),c.type==="PNAME"&&x(S+1,"0040,A123","Person Name","PN",c.value??""),c.type==="UIDREF"&&x(S+1,"0040,A124","UID","UI",c.value??""),c.type==="CODE"&&c.code&&u(S+1,"0040,A168","Concept Code Sequence",c.code),c.type==="NUM"&&(x(S+1,"0040,A300","Measured Value Sequence","SQ"),i(S+2,"FFFE,E000","Item"),c.unit&&u(S+3,"0040,08EA","Measurement Units Code Sequence",c.unit),x(S+3,"0040,A30A","Numeric Value","DS",c.value??""),i(S+2,"FFFE,E00D","Item Delimitation Item"),i(S+1,"FFFE,E0DD","Sequence Delimitation Item")),c.children?.length){x(S+1,"0040,A730","Content Sequence","SQ");for(let m of c.children)r(S+2,m);i(S+1,"FFFE,E0DD","Sequence Delimitation Item")}i(S,"FFFE,E00D","Item Delimitation Item")};for(let[S,c,m,d]of e)x(0,S,c,m,d);x(0,"0040,A040","Value Type","CS","CONTAINER"),u(0,"0040,A043","Concept Name Code Sequence",n),x(0,"0040,A491","Completion Flag","CS","PARTIAL"),x(0,"0040,A493","Verification Flag","CS","UNVERIFIED"),x(0,"0040,A730","Content Sequence","SQ");for(let S of t)r(1,S);return i(0,"FFFE,E0DD","Sequence Delimitation Item"),a.join(`
`)}var B=e=>`1.2.826.0.1.3680043.8.498.${e}`,on=[["0008,0005","Specific Character Set","CS","ISO_IR 100"],["0008,0016","SOP Class UID","UI","1.2.840.10008.5.1.4.1.1.2"],["0008,0018","SOP Instance UID","UI",B(10000000001)],["0008,0020","Study Date","DA","20260312"],["0008,0021","Series Date","DA","20260312"],["0008,0023","Content Date","DA","20260312"],["0008,0030","Study Time","TM","091500"],["0008,0031","Series Time","TM","092210"],["0008,0033","Content Time","TM","092214"],["0008,0050","Accession Number","SH","ACC88410"],["0008,0060","Modality","CS","CT"],["0008,0070","Manufacturer","LO","ACME MEDICAL"],["0008,0080","Institution Name","LO","Example Hospital"],["0008,0090","Referring Physician's Name","PN","SMITH^ANNA"],["0008,1030","Study Description","LO","CT CHEST WITH CONTRAST"],["0008,103E","Series Description","LO","Chest 1.0 B31f"],["0008,1090","Manufacturer's Model Name","LO","ACME CT 64"],["0010,0010","Patient's Name","PN","DOE^JANE"],["0010,0020","Patient ID","LO","TESTPAT010"],["0010,0030","Patient's Birth Date","DA","19700101"],["0010,0040","Patient's Sex","CS","F"],["0010,1010","Patient's Age","AS","056Y"],["0018,0015","Body Part Examined","CS","CHEST"],["0018,0050","Slice Thickness","DS","1.0"],["0018,0060","KVP","DS","120"],["0018,0090","Data Collection Diameter","DS","500"],["0018,1020","Software Versions","LO","V10.2"],["0018,1030","Protocol Name","LO","CHEST_CE"],["0018,1100","Reconstruction Diameter","DS","360"],["0018,1110","Distance Source to Detector","DS","1040"],["0018,1111","Distance Source to Patient","DS","570"],["0018,1120","Gantry/Detector Tilt","DS","0"],["0018,1130","Table Height","DS","160"],["0018,1150","Exposure Time","IS","500"],["0018,1151","X-Ray Tube Current","IS","210"],["0018,1152","Exposure","IS","105"],["0018,1160","Filter Type","SH","BODY"],["0018,1210","Convolution Kernel","SH","B31f"],["0018,5100","Patient Position","CS","HFS"],["0020,000D","Study Instance UID","UI",B(10000000002)],["0020,000E","Series Instance UID","UI",B(10000000003)],["0020,0010","Study ID","SH","4001"],["0020,0011","Series Number","IS","3"],["0020,0013","Instance Number","IS","120"],["0020,0032","Image Position (Patient)","DS","-180\\-180\\-420.5"],["0020,0037","Image Orientation (Patient)","DS","1\\0\\0\\0\\1\\0"],["0020,0052","Frame of Reference UID","UI",B(10000000004)],["0020,1041","Slice Location","DS","-420.5"],["0028,0002","Samples per Pixel","US","1"],["0028,0004","Photometric Interpretation","CS","MONOCHROME2"],["0028,0010","Rows","US","512"],["0028,0011","Columns","US","512"],["0028,0030","Pixel Spacing","DS","0.703\\0.703"],["0028,0100","Bits Allocated","US","16"],["0028,0101","Bits Stored","US","12"],["0028,0102","High Bit","US","11"],["0028,0103","Pixel Representation","US","0"],["0028,1050","Window Center","DS","40"],["0028,1051","Window Width","DS","400"],["0028,1052","Rescale Intercept","DS","-1024"],["0028,1053","Rescale Slope","DS","1"]],j0=Ie(on,{"0008,0018":B(10000000011),"0008,0031":"092840","0008,0033":"092844","0008,103E":"Chest 3.0 B70f low dose","0018,0050":"3.0","0018,0060":"100","0018,1030":"CHEST_LOWDOSE","0018,1100":"340","0018,1151":"120","0018,1152":"60","0018,1210":"B70f","0020,000E":B(10000000013),"0020,0011":"4","0020,0013":"41","0020,0032":"-170\\-170\\-420.5","0028,0030":"0.664\\0.664"}),Hn=[["0008,0060","Modality","CS","MR"],["0008,0070","Manufacturer","LO","ACME MEDICAL"],["0008,0080","Institution Name","LO","Example Hospital"],["0008,1010","Station Name","SH","MR3T01"],["0008,1030","Study Description","LO","MR BRAIN WITH AND WITHOUT CONTRAST"],["0008,103E","Series Description","LO","T1 MPRAGE sag"],["0008,1090","Manufacturer's Model Name","LO","ACME MR 3T"],["0010,0010","Patient's Name","PN","DOE^JANE"],["0010,0020","Patient ID","LO","TESTPAT030"],["0018,0020","Scanning Sequence","CS","GR\\IR"],["0018,0021","Sequence Variant","CS","SK\\SP\\MP"],["0018,0023","MR Acquisition Type","CS","3D"],["0018,0050","Slice Thickness","DS","1.0"],["0018,0080","Repetition Time","DS","2300"],["0018,0081","Echo Time","DS","2.98"],["0018,0082","Inversion Time","DS","900"],["0018,0087","Magnetic Field Strength","DS","3"],["0018,0091","Echo Train Length","IS","1"],["0018,0095","Pixel Bandwidth","DS","240"],["0018,1020","Software Versions","LO","ACME MR V4.1"],["0018,1314","Flip Angle","DS","9"],["0018,1316","SAR","DS","0.12"],["0018,5100","Patient Position","CS","HFS"],["0028,0010","Rows","US","256"],["0028,0011","Columns","US","256"],["0028,0030","Pixel Spacing","DS","1\\1"]],X0=Ie(Hn,{"0018,0081":"2.26","0018,0095":"200","0018,1020":"ACME MR V5.0","0018,1316":"0.15","0028,0010":"320","0028,0011":"320","0028,0030":"0.8\\0.8"}),_n=[["0008,0016","SOP Class UID","UI","1.2.840.10008.5.1.4.1.1.6.1"],["0008,0018","SOP Instance UID","UI",B(30000000001)],["0008,0020","Study Date","DA","20260402"],["0008,0050","Accession Number","SH","ACC41007"],["0008,0060","Modality","CS","US"],["0008,0070","Manufacturer","LO","ACME MEDICAL"],["0008,1030","Study Description","LO","US ABDOMEN"],["0008,1090","Manufacturer's Model Name","LO","ACME US 9"],["0010,0010","Patient's Name","PN","DOE^JANE"],["0010,0020","Patient ID","LO","TESTPAT040"],["0018,5010","Transducer Data","LO","C5-1"],["0018,5020","Processing Function","LO","Abdomen"],["0020,000D","Study Instance UID","UI",B(30000000002)],["0020,000E","Series Instance UID","UI",B(30000000003)],["0028,0002","Samples per Pixel","US","3"],["0028,0004","Photometric Interpretation","CS","YBR_FULL_422"],["0028,0010","Rows","US","600"],["0028,0011","Columns","US","800"]],Gn=[["0008,0016","SOP Class UID","UI","1.2.840.10008.5.1.4.1.1.128"],["0008,0020","Study Date","DA","20260310"],["0008,0030","Study Time","TM","101500"],["0008,0050","Accession Number","SH","ACC99120"],["0008,0060","Modality","CS","PT"],["0008,0070","Manufacturer","LO","ACME MEDICAL"],["0008,0080","Institution Name","LO","Example Hospital"],["0008,0090","Referring Physician's Name","PN","SMITH^ANNA"],["0008,1030","Study Description","LO","PET-CT whole body"],["0008,1090","Manufacturer's Model Name","LO","ACME PET/CT 710"],["0009,0010","Private Creator Data Element","LO","ACME_PET_01"],["0009,1001","Acme Recon Preset","LO","WB_STANDARD"],["0009,1002","Acme Gate Mode","CS","NONE"],["0010,0010","Patient's Name","PN","DOE^JOHN"],["0010,0020","Patient ID","LO","TESTPAT020"],["0010,0030","Patient's Birth Date","DA","19600515"],["0010,0040","Patient's Sex","CS","M"],["0010,1010","Patient's Age","AS","066Y"],["0010,1030","Patient's Weight","DS","82"],["0018,0031","Radiopharmaceutical","LO","FDG"],["0018,1072","Radiopharmaceutical Start Time","TM","093000"],["0018,1074","Radionuclide Total Dose","DS","310000000"],["0018,1075","Radionuclide Half Life","DS","6586.2"],["0020,000D","Study Instance UID","UI",B(40000000001)],["0020,000E","Series Instance UID","UI",B(40000000002)],["0020,0010","Study ID","SH","5120"],["0054,1000","Series Type","CS","STATIC\\IMAGE"],["0054,1001","Units","CS","BQML"],["0054,1100","Randoms Correction Method","CS","DLYD"],["0054,1101","Attenuation Correction Method","LO","CT-based"],["0054,1102","Decay Correction","CS","START"],["0054,1103","Reconstruction Method","LO","OSEM3D"],["0054,1105","Scatter Correction Method","LO","Model-based"],["0054,1321","Decay Factor","DS","1.0221"],["0054,1322","Dose Calibration Factor","DS","3912445"],["0054,1330","Image Index","US","120"],["07A1,0010","Private Creator Data Element","LO","ACME_PACS_1"],["07A1,1010","Acme Series Count","UL","6"],["07A1,1042","Acme Assign To Doctor","SH","100200@10"],["07A1,10A7","Acme Study Referred By","LO","555111"],["07A1,1090","Acme Worklist Key","LO","TESTPAT020|20260310"],["07A3,0010","Private Creator Data Element","LO","ACME_PACS_1"],["07A3,1017","Acme Order Status","SH","CM"],["07A3,1018","Acme Study Reason","ST","suspected recurrence in left axilla?"],["07A3,101B","Acme Reading Physician Id","ST","100200@10"],["07A3,10C8","Acme Grid Token Ae","AE","PACSAE01"]],Y0=Ie(Gn,{"0008,0050":"ANON1","0008,0090":"ANON","0010,0010":"ANON^ANON","0010,0020":"ANON0001","0010,0030":"19600101"});function Vn(e){let n=["mGy","UCUM","mGy"],t=["mGy.cm","UCUM","mGy.cm"],a=e.events.reduce((u,r)=>u+r.dlp,0),x=[...we("Doe^Jane","19700101"),ne(["113811","DCM","CT Accumulated Dose Data"],[N(["113812","DCM","Total Number of Irradiation Events"],e.events.length,["{events}","UCUM","events"]),N(["113813","DCM","CT Dose Length Product Total"],a,t)]),...e.events.map((u,r)=>ne(["113819","DCM","CT Acquisition"],[be(["125203","DCM","Acquisition Protocol"],u.protocol),Bn(["113769","DCM","Irradiation Event UID"],B(e.uidBase+r)),kn(["123014","DCM","Target Region"],["T-D3000","SRT","Chest"]),N(["113830","DCM","Mean CTDIvol"],u.ctdi.toFixed(1),n),N(["113838","DCM","DLP"],u.dlp,t)]))];return Be([["0008,0016","SOP Class UID","UI","1.2.840.10008.5.1.4.1.1.88.67"],["0008,0020","Study Date","DA","20260312"],["0008,0050","Accession Number","SH","ACC88410"],["0008,0060","Modality","CS","SR"],["0008,1030","Study Description","LO","CT chest with contrast, dose report"],["0010,0010","Patient Name","PN","DOE^JANE"],["0010,0020","Patient ID","LO","TESTPAT010"],["0010,0030","Patient Birth Date","DA","19700101"],["0010,0040","Patient Sex","CS","F"]],["113701","DCM","X-Ray Radiation Dose Report"],x)}var qn=[{id:"ct-analyze-one",label:"Analyze one CT slice \u2014 group by module",description:"A single synthetic CT chest slice in pydicom style: no comparison, just a sorted, searchable listing. Turn on Group by module and use the group buttons to jump between Patient, General Study, CT image and Image Pixel.",a:Nn(on)},{id:"ct-protocol-drift",label:"CT protocol drift \u2014 standard vs. low-dose series",description:"The same chest CT reconstructed twice (dcmdump style): slice thickness, kernel, kVp and tube current differ, and the series and instance numbers move. A typical protocol QA check.",a:Ne(on),b:Ne(j0)},{id:"mr-software-upgrade",label:"MR scanner upgrade \u2014 before vs. after (Keyword: value)",description:"A brain MPRAGE before and after a scanner software upgrade, as plain Keyword: value lines: software version, echo time, bandwidth, SAR and matrix size change.",a:Je(Hn),b:Je(X0)},{id:"format-mix",label:"Same image, two formats \u2014 dcmdump vs. DICOM JSON",description:"An ultrasound image pasted as a dcmdump on one side and as DICOM JSON (PS3.18) on the other, with two values changed. Shows the parser lining up different formats.",a:Ne(_n),b:bn(Ie(_n,{"0018,5010":"C1-6","0028,0010":"720"}))},{id:"pet-private-leak",label:"PET-CT private tags \u2014 what an anonymizer left behind (CSV)",description:"A PET-CT export as CSV, raw and after a standard anonymization. The standard patient tags changed, but the private tags still carry a doctor ID, the referrer, the study reason and the patient ID. They show a PHI label, are hidden by Mask patient info, and are matching on both sides. Private tags are grouped per private creator.",a:en(Gn),b:en(Y0)},{id:"sr-ct-dose",label:"Structured report \u2014 CT dose, two exams",description:"A simplified synthetic CT radiation dose report from two exams: repeated CT Acquisition groups are told apart by their protocol, so a dropped Abdomen acquisition and an added Chest delayed one show up as only in A / only in B.",a:Vn({uidBase:50000000100,events:[{protocol:"Scout",ctdi:.3,dlp:14},{protocol:"Chest CE",ctdi:9.8,dlp:330},{protocol:"Abdomen CE",ctdi:11.2,dlp:410}]}),b:Vn({uidBase:50000000200,events:[{protocol:"Scout",ctdi:.3,dlp:14},{protocol:"Chest CE",ctdi:8.1,dlp:270},{protocol:"Chest delayed",ctdi:7.9,dlp:260}]})}];var Te=[{id:"anonymization-check",label:"Anonymization check \u2014 before vs. after",description:"A pydicom-style dump of a CT chest instance before and after a de-identification pass.",a:["(0008, 0018) SOP Instance UID                    UI: '1.2.840.10008.5.1.4.1.1.7.1'","(0008, 0020) Study Date                          DA: '20260110'","(0008, 0050) Accession Number                    SH: 'ACC00931'","(0008, 0060) Modality                            CS: 'CT'","(0008, 0090) Referring Physician's Name          PN: 'Smith^Anna'","(0008, 1030) Study Description                   LO: 'CT CHEST WO CONTRAST'","(0010, 0010) Patient's Name                      PN: 'Doe^John'","(0010, 0020) Patient ID                          LO: 'TESTPAT001'","(0010, 0030) Patient's Birth Date                DA: '19800101'","(0010, 0040) Patient's Sex                       CS: 'M'","(0020, 000D) Study Instance UID                  UI: '1.2.840.10008.1.2.3.4.5.6.7.1'","(0020, 000E) Series Instance UID                 UI: '1.2.840.10008.1.2.3.4.5.6.7.1.1'","(0020, 0013) Instance Number                     IS: '1'"].join(`
`),b:["(0008, 0018) SOP Instance UID                    UI: '1.2.840.10008.5.1.4.1.1.7.1'","(0008, 0020) Study Date                          DA: '20260110'","(0008, 0050) Accession Number                    SH: 'ACC00931'","(0008, 0060) Modality                            CS: 'CT'","(0008, 1030) Study Description                   LO: 'CT CHEST WO CONTRAST'","(0010, 0010) Patient's Name                      PN: 'ANON^PATIENT'","(0010, 0020) Patient ID                          LO: 'ANON0931'","(0010, 0030) Patient's Birth Date                DA: '19000101'","(0010, 0040) Patient's Sex                       CS: 'M'","(0012, 0062) Patient Identity Removed            CS: 'YES'","(0012, 0063) De-identification Method            LO: 'ACME anonymizer v2 - basic profile'","(0020, 000D) Study Instance UID                  UI: '1.2.840.10008.1.2.3.4.5.6.7.1'","(0020, 000E) Series Instance UID                 UI: '1.2.840.10008.1.2.3.4.5.6.7.1.1'","(0020, 0013) Instance Number                     IS: '1'"].join(`
`)},{id:"pacs-migration",label:"PACS migration drift \u2014 dcmdump style",description:"Same instance queried from the old archive and from the new VNA after a lift-and-shift migration.",a:["(0002,0010) UI [1.2.840.10008.1.2.1]                      #  20, 1 TransferSyntaxUID","(0008,0018) UI [1.2.840.10008.5.1.4.1.1.7.2]              #  30, 1 SOPInstanceUID","(0008,0070) LO [ACME Imaging]                             #  12, 1 Manufacturer","(0008,1090) LO [Scanner 9000]                             #  12, 1 ManufacturerModelName","(0018,1020) LO [3.2.1]                                    #   6, 1 SoftwareVersions","(0018,0060) DS [120]                                      #   4, 1 KVP","(0028,0010) US 512                                        #   2, 1 Rows","(0028,0011) US 512                                        #   2, 1 Columns","(0028,1050) DS [40]                                       #   2, 1 WindowCenter","(0028,1051) DS [400]                                      #   4, 1 WindowWidth","(0020,000D) UI [1.2.840.10008.1.2.3.4.9.9.1]              #  30, 1 StudyInstanceUID","(0020,000E) UI [1.2.840.10008.1.2.3.4.9.9.1.1]            #  32, 1 SeriesInstanceUID"].join(`
`),b:["(0002,0010) UI [1.2.840.10008.1.2.4.70]                   #  22, 1 TransferSyntaxUID","(0008,0018) UI [1.2.840.10008.5.1.4.1.1.7.2]              #  30, 1 SOPInstanceUID","(0008,0070) LO [ACME Imaging]                             #  12, 1 Manufacturer","(0008,1090) LO [Scanner 9000]                             #  12, 1 ManufacturerModelName","(0018,1020) LO [3.4.0]                                    #   6, 1 SoftwareVersions","(0018,0060) DS [120]                                      #   4, 1 KVP","(0028,0010) US 512                                        #   2, 1 Rows","(0028,0011) US 512                                        #   2, 1 Columns","(0028,1050) DS [45]                                       #   2, 1 WindowCenter","(0028,1051) DS [400]                                      #   4, 1 WindowWidth","(0020,000D) UI [1.2.840.10008.1.2.3.4.9.9.1]              #  30, 1 StudyInstanceUID","(0020,000E) UI [1.2.840.10008.1.2.3.4.9.9.1.1]            #  32, 1 SeriesInstanceUID","(0028,2110) CS [01]                                       #   2, 1 LossyImageCompression"].join(`
`)},{id:"viewer-two-line-format",label:'PACS viewer export \u2014 two-line "Name / VR+Value" style',description:'A "Name (tag) : / VR: XX  Length: N  Value: ..." style export used by several PACS viewers, including a nested sequence and a private tag.',a:["Number of elements: 12","","Sop Instance Uid (0008,0018) :",'VR: UI  Length: 26 Value: "1.2.840.10008.5.1.4.1.1.2"',"","Study Date (0008,0020) :",'VR: DA  Length:  8 Value: "20260210"',"","Accession Number (0008,0050) :",'VR: SH  Length: 10 Value: "ACC44190"',"","Modality (0008,0060) :",'VR: CS  Length:  2 Value: "CT"',"","Referring Physicians Name (0008,0090) :",'VR: PN  Length: 12 Value: "Smith^Anna"',"","Patients Name (0010,0010) :",'VR: PN  Length: 10 Value: "Doe^John"',"","Patient Id (0010,0020) :",'VR: LO  Length: 10 Value: "TESTPAT003"',"","Referenced Study Sequence (0008,1110) :","VR: SQ  Sequence of 1 items:","Item number 0:","  Number of elements: 1","","  Referenced Sop Instance Uid (0008,1155) :",'  VR: UI  Length: 20 Value: "1.2.3.4.5.6.7.8.9.1"',"","Private Creator Data Element (0009,0010) :",'VR: LO  Length: 12 Value: "ACME_SITE_01"',"","Acme Site Room Number (0009,1010)  (Imp.: ACME_SITE_01) :",'VR: SH  Length:  4 Value: "CT2 "',"","Rows (0028,0010) :","VR: US  Length: 2 Value: 512 "].join(`
`),b:["Number of elements: 11","","Sop Instance Uid (0008,0018) :",'VR: UI  Length: 26 Value: "1.2.840.10008.5.1.4.1.1.2"',"","Study Date (0008,0020) :",'VR: DA  Length:  8 Value: "20260210"',"","Accession Number (0008,0050) :",'VR: SH  Length: 10 Value: "ACC44190"',"","Modality (0008,0060) :",'VR: CS  Length:  2 Value: "CT"',"","Referring Physicians Name (0008,0090) :",'VR: PN  Length:  0 Value: ""',"","Patients Name (0010,0010) :",'VR: PN  Length: 10 Value: "Doe^John"',"","Patient Id (0010,0020) :",'VR: LO  Length: 10 Value: "TESTPAT003"',"","Referenced Study Sequence (0008,1110) :","VR: SQ  Sequence of 2 items:","Item number 0:","  Number of elements: 1","","  Referenced Sop Instance Uid (0008,1155) :",'  VR: UI  Length: 20 Value: "1.2.3.4.5.6.7.8.9.1"',"","Private Creator Data Element (0009,0010) :",'VR: LO  Length: 12 Value: "ACME_SITE_01"',"","Rows (0028,0010) :","VR: US  Length: 2 Value: 512 "].join(`
`)},{id:"worklist-vs-stored",label:"Order vs. performed exam \u2014 plain keyword list",description:"A scheduled MWL export against the tags actually stored for the exam \u2014 a classic protocol-drift QA check.",a:["AccessionNumber: ACC55210","PatientName: Doe^John","PatientID: TESTPAT002","PatientBirthDate: 19750612","Modality: MR","ScheduledStationAETitle: MR1AE","StudyDescription: MR BRAIN WO CONTRAST","RequestedProcedureDescription: MR BRAIN WO CONTRAST"].join(`
`),b:["AccessionNumber: ACC55210","PatientName: Doe^John","PatientID: TESTPAT002","PatientBirthDate: 19750612","Modality: MR","StudyDescription: MR BRAIN WITH CONTRAST","StudyInstanceUID: 1.2.840.10008.1.2.3.4.77.10.1","SeriesInstanceUID: 1.2.840.10008.1.2.3.4.77.10.1.1"].join(`
`)},{id:"sr-obgyn",label:"Structured report \u2014 OB-GYN ultrasound, two exams",description:"A synthetic OB-GYN ultrasound report from two scans two weeks apart: one row per measurement in the Report view, matched by meaning, with one measurement dropped and another added.",a:Wn({ga:94,efw:77,efwUncertainty:11,efwPercentile:9.3,groups:[{code:"11979-2",name:"Abdominal Circumference",mm:"72.56",ga:94,percentile:10.6},{code:"11963-6",name:"Femur Length",mm:"10.76",ga:94,percentile:10.7},{code:"11984-2",name:"Head Circumference",mm:"89.20",ga:95,percentile:10.9}]}),b:Wn({ga:108,efw:152,efwUncertainty:19,efwPercentile:11.8,groups:[{code:"11979-2",name:"Abdominal Circumference",mm:"90.31",ga:109,percentile:12.4},{code:"11963-6",name:"Femur Length",mm:"17.42",ga:108,percentile:11.9},{code:"11820-8",name:"Biparietal Diameter",mm:"26.80",ga:108,percentile:10.2}]})},...qn];function Wn(e){let n=be(["11951-1","LN","Fetus ID"],"1","HAS OBS CONTEXT"),t=rn(["121401","DCM","Derivation"],["R-00317","SRT","Mean"]),a=[...we(),ne(["121111","DCM","Summary"],[xn(["11778-8","LN","EDD"],"20270419"),xn(["11955-2","LN","LMP"],"20260713"),ne(["125008","DCM","Fetus Summary"],[n,N(["11884-4","LN","Average Ultrasound Age"],e.ga,nn),N(["11727-5","LN","Estimated Weight"],e.efw,tn,[{...N(["R-00363","SRT","+/-, range of measurement uncertainty"],e.efwUncertainty,tn),rel:"HAS PROPERTIES"},rn(["121420","DCM","Equation"],["11746-5","LN","EFW by AC, FL, HC, Hadlock 1985"],"INFERRED FROM")]),N(["11767-1","LN","EFW percentile rank"],e.efwPercentile,an)])]),ne(["125002","DCM","Fetal Biometry"],[n,...e.groups.map(i=>ne(["125005","DCM","Biometry Group"],[N([i.code,"LN",i.name],i.mm,wn,[t]),N(["18185-9","LN","Gestational Age"],i.ga,nn),N(["125012","DCM","Growth Percentile Rank"],i.percentile,an)]))])];return Be([["0008,0016","SOP Class UID","UI","1.2.840.10008.5.1.4.1.1.88.33"],["0008,0020","Study Date","DA","20260105"],["0008,0050","Accession Number","SH","ACC77120"],["0008,0060","Modality","CS","SR"],["0008,1030","Study Description","LO","OB-GYN ultrasound"],["0010,0010","Patient Name","PN","DOE^JANE"],["0010,0020","Patient ID","LO","TESTPAT004"],["0010,0030","Patient Birth Date","DA","19900101"],["0010,0040","Patient Sex","CS","F"]],["125000","DCM","OB-GYN Ultrasound Procedure Report"],a)}var Sn=["File Meta","SOP Common","Patient","General Study","Patient Study","Clinical Trial","General Series","Frame of Reference","Procedure & Request","Person Identification","General Equipment","General Image","Image Plane","Image Pixel","Contrast/Bolus","CT / MR Image","Nuclear Medicine / PET","Ultrasound","VOI LUT","Palette Color LUT","Multi-frame","Waveform","SR Document","Presentation State","Radiotherapy","Encapsulated Document","Overlay","Curve","De-identification","Code Sequence Items","Other (not in dictionary)"],Qn="Private: ",cn="Private (creator unknown)",K0=[{tag:"0002,0000",keyword:"FileMetaInformationGroupLength",name:"File Meta Information Group Length",vr:"UL",category:"File Meta"},{tag:"0002,0001",keyword:"FileMetaInformationVersion",name:"File Meta Information Version",vr:"OB",category:"File Meta"},{tag:"0002,0002",keyword:"MediaStorageSOPClassUID",name:"Media Storage SOP Class UID",vr:"UI",category:"File Meta"},{tag:"0002,0003",keyword:"MediaStorageSOPInstanceUID",name:"Media Storage SOP Instance UID",vr:"UI",category:"File Meta"},{tag:"0002,0010",keyword:"TransferSyntaxUID",name:"Transfer Syntax UID",vr:"UI",category:"File Meta"},{tag:"0002,0012",keyword:"ImplementationClassUID",name:"Implementation Class UID",vr:"UI",category:"File Meta"},{tag:"0002,0013",keyword:"ImplementationVersionName",name:"Implementation Version Name",vr:"SH",category:"File Meta"},{tag:"0002,0016",keyword:"SourceApplicationEntityTitle",name:"Source Application Entity Title",vr:"AE",category:"File Meta"},{tag:"0002,0100",keyword:"PrivateInformationCreatorUID",name:"Private Information Creator UID",vr:"UI",category:"File Meta"},{tag:"0002,0102",keyword:"PrivateInformation",name:"Private Information",vr:"OB",category:"File Meta"},{tag:"0008,0005",keyword:"SpecificCharacterSet",name:"Specific Character Set",vr:"CS",category:"SOP Common"},{tag:"0008,0008",keyword:"ImageType",name:"Image Type",vr:"CS",category:"SOP Common"},{tag:"0008,0012",keyword:"InstanceCreationDate",name:"Instance Creation Date",vr:"DA",category:"SOP Common"},{tag:"0008,0013",keyword:"InstanceCreationTime",name:"Instance Creation Time",vr:"TM",category:"SOP Common"},{tag:"0008,0014",keyword:"InstanceCreatorUID",name:"Instance Creator UID",vr:"UI",category:"SOP Common"},{tag:"0008,0016",keyword:"SOPClassUID",name:"SOP Class UID",vr:"UI",category:"SOP Common"},{tag:"0008,0018",keyword:"SOPInstanceUID",name:"SOP Instance UID",vr:"UI",category:"SOP Common"},{tag:"0008,0201",keyword:"TimezoneOffsetFromUTC",name:"Timezone Offset From UTC",vr:"SH",category:"SOP Common"},{tag:"0008,0020",keyword:"StudyDate",name:"Study Date",vr:"DA",category:"General Study"},{tag:"0008,0021",keyword:"SeriesDate",name:"Series Date",vr:"DA",category:"General Series"},{tag:"0008,0022",keyword:"AcquisitionDate",name:"Acquisition Date",vr:"DA",category:"General Image"},{tag:"0008,0023",keyword:"ContentDate",name:"Content Date",vr:"DA",category:"General Image"},{tag:"0008,0030",keyword:"StudyTime",name:"Study Time",vr:"TM",category:"General Study"},{tag:"0008,0031",keyword:"SeriesTime",name:"Series Time",vr:"TM",category:"General Series"},{tag:"0008,0032",keyword:"AcquisitionTime",name:"Acquisition Time",vr:"TM",category:"General Image"},{tag:"0008,0033",keyword:"ContentTime",name:"Content Time",vr:"TM",category:"General Image"},{tag:"0008,0050",keyword:"AccessionNumber",name:"Accession Number",vr:"SH",category:"General Study"},{tag:"0008,0051",keyword:"IssuerOfAccessionNumberSequence",name:"Issuer of Accession Number Sequence",vr:"SQ",category:"General Study"},{tag:"0008,0060",keyword:"Modality",name:"Modality",vr:"CS",category:"General Series"},{tag:"0008,0061",keyword:"ModalitiesInStudy",name:"Modalities in Study",vr:"CS",category:"General Study"},{tag:"0008,0064",keyword:"ConversionType",name:"Conversion Type",vr:"CS",category:"General Image"},{tag:"0008,0068",keyword:"PresentationIntentType",name:"Presentation Intent Type",vr:"CS",category:"General Series"},{tag:"0008,0070",keyword:"Manufacturer",name:"Manufacturer",vr:"LO",category:"General Equipment"},{tag:"0008,0080",keyword:"InstitutionName",name:"Institution Name",vr:"LO",category:"General Equipment"},{tag:"0008,0081",keyword:"InstitutionAddress",name:"Institution Address",vr:"ST",category:"General Equipment"},{tag:"0008,0090",keyword:"ReferringPhysicianName",name:"Referring Physician's Name",vr:"PN",category:"General Study",phi:!0},{tag:"0008,0096",keyword:"ReferringPhysicianIdentificationSequence",name:"Referring Physician Identification Sequence",vr:"SQ",category:"General Study"},{tag:"0008,1010",keyword:"StationName",name:"Station Name",vr:"SH",category:"General Equipment"},{tag:"0008,1030",keyword:"StudyDescription",name:"Study Description",vr:"LO",category:"General Study"},{tag:"0008,103E",keyword:"SeriesDescription",name:"Series Description",vr:"LO",category:"General Series"},{tag:"0008,1040",keyword:"InstitutionalDepartmentName",name:"Institutional Department Name",vr:"LO",category:"General Equipment"},{tag:"0008,1048",keyword:"PhysiciansOfRecord",name:"Physician(s) of Record",vr:"PN",category:"General Study",phi:!0},{tag:"0008,1050",keyword:"PerformingPhysicianName",name:"Performing Physician's Name",vr:"PN",category:"General Study",phi:!0},{tag:"0008,1060",keyword:"NameOfPhysiciansReadingStudy",name:"Name of Physician(s) Reading Study",vr:"PN",category:"General Study",phi:!0},{tag:"0008,1070",keyword:"OperatorsName",name:"Operators' Name",vr:"PN",category:"General Series",phi:!0},{tag:"0008,1080",keyword:"AdmittingDiagnosesDescription",name:"Admitting Diagnoses Description",vr:"LO",category:"General Study"},{tag:"0008,1090",keyword:"ManufacturerModelName",name:"Manufacturer's Model Name",vr:"LO",category:"General Equipment"},{tag:"0008,1110",keyword:"ReferencedStudySequence",name:"Referenced Study Sequence",vr:"SQ",category:"General Study"},{tag:"0008,1111",keyword:"ReferencedPerformedProcedureStepSequence",name:"Referenced Performed Procedure Step Sequence",vr:"SQ",category:"General Study"},{tag:"0008,1115",keyword:"ReferencedSeriesSequence",name:"Referenced Series Sequence",vr:"SQ",category:"General Study"},{tag:"0008,1120",keyword:"ReferencedPatientSequence",name:"Referenced Patient Sequence",vr:"SQ",category:"General Study"},{tag:"0008,1140",keyword:"ReferencedImageSequence",name:"Referenced Image Sequence",vr:"SQ",category:"General Image"},{tag:"0008,1150",keyword:"ReferencedSOPClassUID",name:"Referenced SOP Class UID",vr:"UI",category:"General Image"},{tag:"0008,1155",keyword:"ReferencedSOPInstanceUID",name:"Referenced SOP Instance UID",vr:"UI",category:"General Image"},{tag:"0008,1250",keyword:"RelatedSeriesSequence",name:"Related Series Sequence",vr:"SQ",category:"General Series"},{tag:"0008,2111",keyword:"DerivationDescription",name:"Derivation Description",vr:"ST",category:"General Image"},{tag:"0008,9209",keyword:"AcquisitionContrast",name:"Acquisition Contrast",vr:"CS",category:"General Series"},{tag:"0010,0010",keyword:"PatientName",name:"Patient's Name",vr:"PN",category:"Patient",phi:!0},{tag:"0010,0020",keyword:"PatientID",name:"Patient ID",vr:"LO",category:"Patient",phi:!0},{tag:"0010,0021",keyword:"IssuerOfPatientID",name:"Issuer of Patient ID",vr:"LO",category:"Patient"},{tag:"0010,0030",keyword:"PatientBirthDate",name:"Patient's Birth Date",vr:"DA",category:"Patient",phi:!0},{tag:"0010,0032",keyword:"PatientBirthTime",name:"Patient's Birth Time",vr:"TM",category:"Patient",phi:!0},{tag:"0010,0040",keyword:"PatientSex",name:"Patient's Sex",vr:"CS",category:"Patient"},{tag:"0010,0050",keyword:"PatientInsurancePlanCodeSequence",name:"Patient Insurance Plan Code Sequence",vr:"SQ",category:"Patient"},{tag:"0010,1000",keyword:"OtherPatientIDs",name:"Other Patient IDs",vr:"LO",category:"Patient",phi:!0},{tag:"0010,1001",keyword:"OtherPatientNames",name:"Other Patient Names",vr:"PN",category:"Patient",phi:!0},{tag:"0010,1010",keyword:"PatientAge",name:"Patient's Age",vr:"AS",category:"Patient"},{tag:"0010,1020",keyword:"PatientSize",name:"Patient's Size",vr:"DS",category:"Patient"},{tag:"0010,1030",keyword:"PatientWeight",name:"Patient's Weight",vr:"DS",category:"Patient"},{tag:"0010,1040",keyword:"PatientAddress",name:"Patient's Address",vr:"LO",category:"Patient",phi:!0},{tag:"0010,1060",keyword:"PatientMotherBirthName",name:"Patient's Mother's Birth Name",vr:"PN",category:"Patient",phi:!0},{tag:"0010,2000",keyword:"MedicalAlerts",name:"Medical Alerts",vr:"LO",category:"Patient"},{tag:"0010,2110",keyword:"Allergies",name:"Allergies",vr:"LO",category:"Patient"},{tag:"0010,2150",keyword:"CountryOfResidence",name:"Country of Residence",vr:"LO",category:"Patient"},{tag:"0010,2152",keyword:"RegionOfResidence",name:"Region of Residence",vr:"LO",category:"Patient"},{tag:"0010,2154",keyword:"PatientTelephoneNumbers",name:"Patient's Telephone Numbers",vr:"SH",category:"Patient",phi:!0},{tag:"0010,2160",keyword:"EthnicGroup",name:"Ethnic Group",vr:"SH",category:"Patient"},{tag:"0010,2180",keyword:"Occupation",name:"Occupation",vr:"SH",category:"Patient"},{tag:"0010,21A0",keyword:"SmokingStatus",name:"Smoking Status",vr:"CS",category:"Patient"},{tag:"0010,21B0",keyword:"AdditionalPatientHistory",name:"Additional Patient History",vr:"LT",category:"Patient"},{tag:"0010,21C0",keyword:"PregnancyStatus",name:"Pregnancy Status",vr:"US",category:"Patient"},{tag:"0010,4000",keyword:"PatientComments",name:"Patient Comments",vr:"LT",category:"Patient"},{tag:"0010,1080",keyword:"MilitaryRank",name:"Military Rank",vr:"LO",category:"Patient Study"},{tag:"0038,0010",keyword:"AdmissionID",name:"Admission ID",vr:"LO",category:"Patient Study"},{tag:"0038,0011",keyword:"IssuerOfAdmissionID",name:"Issuer of Admission ID",vr:"LO",category:"Patient Study"},{tag:"0038,0020",keyword:"AdmittingDate",name:"Admitting Date",vr:"DA",category:"Patient Study"},{tag:"0038,0021",keyword:"AdmittingTime",name:"Admitting Time",vr:"TM",category:"Patient Study"},{tag:"0038,0300",keyword:"CurrentPatientLocation",name:"Current Patient Location",vr:"LO",category:"Patient Study"},{tag:"0038,0400",keyword:"PatientInstitutionResidence",name:"Patient\u2019s Institution Residence",vr:"LO",category:"Patient Study"},{tag:"0038,0500",keyword:"PatientState",name:"Patient State",vr:"LO",category:"Patient Study"},{tag:"0032,1032",keyword:"RequestingPhysician",name:"Requesting Physician",vr:"PN",category:"Procedure & Request",phi:!0},{tag:"0032,1033",keyword:"RequestingService",name:"Requesting Service",vr:"LO",category:"Procedure & Request"},{tag:"0032,1060",keyword:"RequestedProcedureDescription",name:"Requested Procedure Description",vr:"LO",category:"Procedure & Request"},{tag:"0032,1064",keyword:"RequestedProcedureCodeSequence",name:"Requested Procedure Code Sequence",vr:"SQ",category:"Procedure & Request"},{tag:"0032,4000",keyword:"StudyComments",name:"Study Comments",vr:"LT",category:"Procedure & Request"},{tag:"0040,0001",keyword:"ScheduledStationAETitle",name:"Scheduled Station AE Title",vr:"AE",category:"Procedure & Request"},{tag:"0040,0002",keyword:"ScheduledProcedureStepStartDate",name:"Scheduled Procedure Step Start Date",vr:"DA",category:"Procedure & Request"},{tag:"0040,0003",keyword:"ScheduledProcedureStepStartTime",name:"Scheduled Procedure Step Start Time",vr:"TM",category:"Procedure & Request"},{tag:"0040,0009",keyword:"ScheduledProcedureStepID",name:"Scheduled Procedure Step ID",vr:"SH",category:"Procedure & Request"},{tag:"0040,0010",keyword:"ScheduledStationName",name:"Scheduled Station Name",vr:"SH",category:"Procedure & Request"},{tag:"0040,0100",keyword:"ScheduledProcedureStepSequence",name:"Scheduled Procedure Step Sequence",vr:"SQ",category:"Procedure & Request"},{tag:"0040,0244",keyword:"PerformedProcedureStepStartDate",name:"Performed Procedure Step Start Date",vr:"DA",category:"Procedure & Request"},{tag:"0040,0245",keyword:"PerformedProcedureStepStartTime",name:"Performed Procedure Step Start Time",vr:"TM",category:"Procedure & Request"},{tag:"0040,0253",keyword:"PerformedProcedureStepID",name:"Performed Procedure Step ID",vr:"SH",category:"Procedure & Request"},{tag:"0040,0254",keyword:"PerformedProcedureStepDescription",name:"Performed Procedure Step Description",vr:"LO",category:"Procedure & Request"},{tag:"0040,1001",keyword:"RequestedProcedureID",name:"Requested Procedure ID",vr:"SH",category:"Procedure & Request"},{tag:"0040,A010",keyword:"RelationshipType",name:"Relationship Type",vr:"CS",category:"SR Document"},{tag:"0040,A040",keyword:"ValueType",name:"Value Type",vr:"CS",category:"SR Document"},{tag:"0040,A043",keyword:"ConceptNameCodeSequence",name:"Concept Name Code Sequence",vr:"SQ",category:"SR Document"},{tag:"0040,A160",keyword:"TextValue",name:"Text Value",vr:"UT",category:"SR Document"},{tag:"0040,A168",keyword:"ConceptCodeSequence",name:"Concept Code Sequence",vr:"SQ",category:"SR Document"},{tag:"0040,A730",keyword:"ContentSequence",name:"Content Sequence",vr:"SQ",category:"SR Document"},{tag:"0018,0015",keyword:"BodyPartExamined",name:"Body Part Examined",vr:"CS",category:"General Series"},{tag:"0018,1000",keyword:"DeviceSerialNumber",name:"Device Serial Number",vr:"LO",category:"General Equipment"},{tag:"0018,1020",keyword:"SoftwareVersions",name:"Software Versions",vr:"LO",category:"General Equipment"},{tag:"0018,1030",keyword:"ProtocolName",name:"Protocol Name",vr:"LO",category:"General Series"},{tag:"0018,5100",keyword:"PatientPosition",name:"Patient Position",vr:"CS",category:"General Series"},{tag:"0018,6000",keyword:"Sensitivity",name:"Sensitivity",vr:"DS",category:"General Series"},{tag:"0020,000D",keyword:"StudyInstanceUID",name:"Study Instance UID",vr:"UI",category:"General Study"},{tag:"0020,000E",keyword:"SeriesInstanceUID",name:"Series Instance UID",vr:"UI",category:"General Series"},{tag:"0020,0010",keyword:"StudyID",name:"Study ID",vr:"SH",category:"General Study"},{tag:"0020,0011",keyword:"SeriesNumber",name:"Series Number",vr:"IS",category:"General Series"},{tag:"0020,0012",keyword:"AcquisitionNumber",name:"Acquisition Number",vr:"IS",category:"General Image"},{tag:"0020,0013",keyword:"InstanceNumber",name:"Instance Number",vr:"IS",category:"General Image"},{tag:"0020,0020",keyword:"PatientOrientation",name:"Patient Orientation",vr:"CS",category:"General Image"},{tag:"0020,0032",keyword:"ImagePositionPatient",name:"Image Position (Patient)",vr:"DS",category:"Image Plane"},{tag:"0020,0037",keyword:"ImageOrientationPatient",name:"Image Orientation (Patient)",vr:"DS",category:"Image Plane"},{tag:"0020,0052",keyword:"FrameOfReferenceUID",name:"Frame of Reference UID",vr:"UI",category:"Frame of Reference"},{tag:"0020,0060",keyword:"Laterality",name:"Laterality",vr:"CS",category:"General Series"},{tag:"0020,0062",keyword:"ImageLaterality",name:"Image Laterality",vr:"CS",category:"General Image"},{tag:"0020,0100",keyword:"TemporalPositionIdentifier",name:"Temporal Position Identifier",vr:"IS",category:"General Image"},{tag:"0020,1002",keyword:"ImagesInAcquisition",name:"Images in Acquisition",vr:"IS",category:"General Series"},{tag:"0020,1040",keyword:"PositionReferenceIndicator",name:"Position Reference Indicator",vr:"LO",category:"Frame of Reference"},{tag:"0020,1041",keyword:"SliceLocation",name:"Slice Location",vr:"DS",category:"Image Plane"},{tag:"0020,4000",keyword:"ImageComments",name:"Image Comments",vr:"LT",category:"General Image"},{tag:"0018,0010",keyword:"ContrastBolusAgent",name:"Contrast/Bolus Agent",vr:"LO",category:"Contrast/Bolus"},{tag:"0018,0012",keyword:"ContrastBolusAgentSequence",name:"Contrast/Bolus Agent Sequence",vr:"SQ",category:"Contrast/Bolus"},{tag:"0018,1040",keyword:"ContrastBolusRoute",name:"Contrast/Bolus Route",vr:"LO",category:"Contrast/Bolus"},{tag:"0018,1041",keyword:"ContrastBolusVolume",name:"Contrast/Bolus Volume",vr:"DS",category:"Contrast/Bolus"},{tag:"0018,1042",keyword:"ContrastBolusStartTime",name:"Contrast/Bolus Start Time",vr:"TM",category:"Contrast/Bolus"},{tag:"0018,1043",keyword:"ContrastBolusStopTime",name:"Contrast/Bolus Stop Time",vr:"TM",category:"Contrast/Bolus"},{tag:"0018,1044",keyword:"ContrastBolusTotalDose",name:"Contrast/Bolus Total Dose",vr:"DS",category:"Contrast/Bolus"},{tag:"0018,1049",keyword:"ContrastBolusIngredientConcentration",name:"Contrast/Bolus Ingredient Concentration",vr:"DS",category:"Contrast/Bolus"},{tag:"0018,0020",keyword:"ScanningSequence",name:"Scanning Sequence",vr:"CS",category:"CT / MR Image"},{tag:"0018,0021",keyword:"SequenceVariant",name:"Sequence Variant",vr:"CS",category:"CT / MR Image"},{tag:"0018,0022",keyword:"ScanOptions",name:"Scan Options",vr:"CS",category:"CT / MR Image"},{tag:"0018,0023",keyword:"MRAcquisitionType",name:"MR Acquisition Type",vr:"CS",category:"CT / MR Image"},{tag:"0018,0024",keyword:"SequenceName",name:"Sequence Name",vr:"SH",category:"CT / MR Image"},{tag:"0018,0025",keyword:"AngioFlag",name:"Angio Flag",vr:"CS",category:"CT / MR Image"},{tag:"0018,0050",keyword:"SliceThickness",name:"Slice Thickness",vr:"DS",category:"Image Plane"},{tag:"0018,0060",keyword:"KVP",name:"KVP",vr:"DS",category:"CT / MR Image"},{tag:"0018,0080",keyword:"RepetitionTime",name:"Repetition Time",vr:"DS",category:"CT / MR Image"},{tag:"0018,0081",keyword:"EchoTime",name:"Echo Time",vr:"DS",category:"CT / MR Image"},{tag:"0018,0082",keyword:"InversionTime",name:"Inversion Time",vr:"DS",category:"CT / MR Image"},{tag:"0018,0083",keyword:"NumberOfAverages",name:"Number of Averages",vr:"DS",category:"CT / MR Image"},{tag:"0018,0084",keyword:"ImagingFrequency",name:"Imaging Frequency",vr:"DS",category:"CT / MR Image"},{tag:"0018,0085",keyword:"ImagedNucleus",name:"Imaged Nucleus",vr:"SH",category:"CT / MR Image"},{tag:"0018,0086",keyword:"EchoNumbers",name:"Echo Number(s)",vr:"IS",category:"CT / MR Image"},{tag:"0018,0087",keyword:"MagneticFieldStrength",name:"Magnetic Field Strength",vr:"DS",category:"CT / MR Image"},{tag:"0018,0088",keyword:"SpacingBetweenSlices",name:"Spacing Between Slices",vr:"DS",category:"Image Plane"},{tag:"0018,0089",keyword:"NumberOfPhaseEncodingSteps",name:"Number of Phase Encoding Steps",vr:"IS",category:"CT / MR Image"},{tag:"0018,0090",keyword:"DataCollectionDiameter",name:"Data Collection Diameter",vr:"DS",category:"CT / MR Image"},{tag:"0018,0091",keyword:"EchoTrainLength",name:"Echo Train Length",vr:"IS",category:"CT / MR Image"},{tag:"0018,0093",keyword:"PercentSampling",name:"Percent Sampling",vr:"DS",category:"CT / MR Image"},{tag:"0018,0094",keyword:"PercentPhaseFieldOfView",name:"Percent Phase Field of View",vr:"DS",category:"CT / MR Image"},{tag:"0018,0095",keyword:"PixelBandwidth",name:"Pixel Bandwidth",vr:"DS",category:"CT / MR Image"},{tag:"0018,1100",keyword:"ReconstructionDiameter",name:"Reconstruction Diameter",vr:"DS",category:"CT / MR Image"},{tag:"0018,1110",keyword:"DistanceSourceToDetector",name:"Distance Source to Detector",vr:"DS",category:"CT / MR Image"},{tag:"0018,1111",keyword:"DistanceSourceToPatient",name:"Distance Source to Patient",vr:"DS",category:"CT / MR Image"},{tag:"0018,1114",keyword:"EstimatedRadiographicMagnificationFactor",name:"Estimated Radiographic Magnification Factor",vr:"DS",category:"CT / MR Image"},{tag:"0018,1120",keyword:"GantryDetectorTilt",name:"Gantry/Detector Tilt",vr:"DS",category:"CT / MR Image"},{tag:"0018,1130",keyword:"TableHeight",name:"Table Height",vr:"DS",category:"CT / MR Image"},{tag:"0018,1140",keyword:"RotationDirection",name:"Rotation Direction",vr:"CS",category:"CT / MR Image"},{tag:"0018,1150",keyword:"ExposureTime",name:"Exposure Time",vr:"IS",category:"CT / MR Image"},{tag:"0018,1151",keyword:"XRayTubeCurrent",name:"X-Ray Tube Current",vr:"IS",category:"CT / MR Image"},{tag:"0018,1152",keyword:"Exposure",name:"Exposure",vr:"IS",category:"CT / MR Image"},{tag:"0018,1153",keyword:"ExposureInuAs",name:"Exposure in \xB5As",vr:"IS",category:"CT / MR Image"},{tag:"0018,1160",keyword:"FilterType",name:"Filter Type",vr:"SH",category:"CT / MR Image"},{tag:"0018,1170",keyword:"GeneratorPower",name:"Generator Power",vr:"IS",category:"CT / MR Image"},{tag:"0018,1190",keyword:"FocalSpots",name:"Focal Spot(s)",vr:"DS",category:"CT / MR Image"},{tag:"0018,1200",keyword:"DateOfLastCalibration",name:"Date of Last Calibration",vr:"DA",category:"General Equipment"},{tag:"0018,1201",keyword:"TimeOfLastCalibration",name:"Time of Last Calibration",vr:"TM",category:"General Equipment"},{tag:"0018,1210",keyword:"ConvolutionKernel",name:"Convolution Kernel",vr:"SH",category:"CT / MR Image"},{tag:"0018,1250",keyword:"ReceiveCoilName",name:"Receive Coil Name",vr:"SH",category:"CT / MR Image"},{tag:"0018,1251",keyword:"TransmitCoilName",name:"Transmit Coil Name",vr:"SH",category:"CT / MR Image"},{tag:"0018,1310",keyword:"AcquisitionMatrix",name:"Acquisition Matrix",vr:"US",category:"CT / MR Image"},{tag:"0018,1312",keyword:"InPlanePhaseEncodingDirection",name:"In-plane Phase Encoding Direction",vr:"CS",category:"CT / MR Image"},{tag:"0018,1314",keyword:"FlipAngle",name:"Flip Angle",vr:"DS",category:"CT / MR Image"},{tag:"0018,1315",keyword:"VariableFlipAngleFlag",name:"Variable Flip Angle Flag",vr:"CS",category:"CT / MR Image"},{tag:"0018,1316",keyword:"SAR",name:"SAR",vr:"DS",category:"CT / MR Image"},{tag:"0018,9004",keyword:"ContentQualification",name:"Content Qualification",vr:"CS",category:"CT / MR Image"},{tag:"0018,9073",keyword:"AcquisitionDuration",name:"Acquisition Duration",vr:"FD",category:"CT / MR Image"},{tag:"0018,9345",keyword:"CTDIvol",name:"CTDIvol",vr:"FD",category:"CT / MR Image"},{tag:"0028,0002",keyword:"SamplesPerPixel",name:"Samples per Pixel",vr:"US",category:"Image Pixel"},{tag:"0028,0004",keyword:"PhotometricInterpretation",name:"Photometric Interpretation",vr:"CS",category:"Image Pixel"},{tag:"0028,0006",keyword:"PlanarConfiguration",name:"Planar Configuration",vr:"US",category:"Image Pixel"},{tag:"0028,0008",keyword:"NumberOfFrames",name:"Number of Frames",vr:"IS",category:"Multi-frame"},{tag:"0028,0009",keyword:"FrameIncrementPointer",name:"Frame Increment Pointer",vr:"AT",category:"Multi-frame"},{tag:"0028,0010",keyword:"Rows",name:"Rows",vr:"US",category:"Image Pixel"},{tag:"0028,0011",keyword:"Columns",name:"Columns",vr:"US",category:"Image Pixel"},{tag:"0028,0030",keyword:"PixelSpacing",name:"Pixel Spacing",vr:"DS",category:"Image Plane"},{tag:"0028,0034",keyword:"PixelAspectRatio",name:"Pixel Aspect Ratio",vr:"IS",category:"Image Plane"},{tag:"0028,0100",keyword:"BitsAllocated",name:"Bits Allocated",vr:"US",category:"Image Pixel"},{tag:"0028,0101",keyword:"BitsStored",name:"Bits Stored",vr:"US",category:"Image Pixel"},{tag:"0028,0102",keyword:"HighBit",name:"High Bit",vr:"US",category:"Image Pixel"},{tag:"0028,0103",keyword:"PixelRepresentation",name:"Pixel Representation",vr:"US",category:"Image Pixel"},{tag:"0028,0106",keyword:"SmallestImagePixelValue",name:"Smallest Image Pixel Value",vr:"US",category:"Image Pixel"},{tag:"0028,0107",keyword:"LargestImagePixelValue",name:"Largest Image Pixel Value",vr:"US",category:"Image Pixel"},{tag:"0028,0120",keyword:"PixelPaddingValue",name:"Pixel Padding Value",vr:"US",category:"Image Pixel"},{tag:"0028,0300",keyword:"QualityControlImage",name:"Quality Control Image",vr:"CS",category:"General Image"},{tag:"0028,0301",keyword:"BurnedInAnnotation",name:"Burned In Annotation",vr:"CS",category:"General Image"},{tag:"0028,1040",keyword:"PixelIntensityRelationship",name:"Pixel Intensity Relationship",vr:"CS",category:"CT / MR Image"},{tag:"0028,1050",keyword:"WindowCenter",name:"Window Center",vr:"DS",category:"VOI LUT"},{tag:"0028,1051",keyword:"WindowWidth",name:"Window Width",vr:"DS",category:"VOI LUT"},{tag:"0028,1052",keyword:"RescaleIntercept",name:"Rescale Intercept",vr:"DS",category:"CT / MR Image"},{tag:"0028,1053",keyword:"RescaleSlope",name:"Rescale Slope",vr:"DS",category:"CT / MR Image"},{tag:"0028,1054",keyword:"RescaleType",name:"Rescale Type",vr:"LO",category:"CT / MR Image"},{tag:"0028,1055",keyword:"WindowCenterWidthExplanation",name:"Window Center & Width Explanation",vr:"LO",category:"VOI LUT"},{tag:"0028,2110",keyword:"LossyImageCompression",name:"Lossy Image Compression",vr:"CS",category:"General Image"},{tag:"0028,2112",keyword:"LossyImageCompressionRatio",name:"Lossy Image Compression Ratio",vr:"DS",category:"General Image"},{tag:"0028,2114",keyword:"LossyImageCompressionMethod",name:"Lossy Image Compression Method",vr:"CS",category:"General Image"},{tag:"0028,3000",keyword:"ModalityLUTSequence",name:"Modality LUT Sequence",vr:"SQ",category:"CT / MR Image"},{tag:"0028,3002",keyword:"LUTDescriptor",name:"LUT Descriptor",vr:"US",category:"CT / MR Image"},{tag:"0028,3003",keyword:"LUTExplanation",name:"LUT Explanation",vr:"LO",category:"CT / MR Image"},{tag:"5200,9229",keyword:"SharedFunctionalGroupsSequence",name:"Shared Functional Groups Sequence",vr:"SQ",category:"Multi-frame"},{tag:"5200,9230",keyword:"PerFrameFunctionalGroupsSequence",name:"Per-frame Functional Groups Sequence",vr:"SQ",category:"Multi-frame"},{tag:"0012,0062",keyword:"PatientIdentityRemoved",name:"Patient Identity Removed",vr:"CS",category:"De-identification"},{tag:"0012,0063",keyword:"DeidentificationMethod",name:"De-identification Method",vr:"LO",category:"De-identification"},{tag:"0012,0064",keyword:"DeidentificationMethodCodeSequence",name:"De-identification Method Code Sequence",vr:"SQ",category:"De-identification"},{tag:"0008,0100",keyword:"CodeValue",name:"Code Value",vr:"SH",category:"Code Sequence Items"},{tag:"0008,0102",keyword:"CodingSchemeDesignator",name:"Coding Scheme Designator",vr:"SH",category:"Code Sequence Items"},{tag:"0008,0103",keyword:"CodingSchemeVersion",name:"Coding Scheme Version",vr:"SH",category:"Code Sequence Items"},{tag:"0008,0104",keyword:"CodeMeaning",name:"Code Meaning",vr:"LO",category:"Code Sequence Items"},{tag:"0040,0275",keyword:"RequestAttributesSequence",name:"Request Attributes Sequence",vr:"SQ",category:"Procedure & Request"},{tag:"0040,0007",keyword:"ScheduledProcedureStepDescription",name:"Scheduled Procedure Step Description",vr:"LO",category:"Procedure & Request"},{tag:"0008,1052",keyword:"PerformingPhysicianIdentificationSequence",name:"Performing Physician Identification Sequence",vr:"SQ",category:"General Study"},{tag:"0032,1030",keyword:"ReasonForStudy",name:"Reason for Study",vr:"LO",category:"General Study"},{tag:"0032,1070",keyword:"RequestedContrastAgent",name:"Requested Contrast Agent",vr:"LO",category:"Procedure & Request"},{tag:"0008,2112",keyword:"SourceImageSequence",name:"Source Image Sequence",vr:"SQ",category:"General Image"},{tag:"0010,1081",keyword:"BranchOfService",name:"Branch of Service",vr:"LO",category:"Patient"},{tag:"0010,1090",keyword:"MedicalRecordLocator",name:"Medical Record Locator",vr:"LO",category:"Patient",phi:!0},{tag:"0012,0010",keyword:"ClinicalTrialSponsorName",name:"Clinical Trial Sponsor Name",vr:"LO",category:"Clinical Trial"},{tag:"0012,0020",keyword:"ClinicalTrialProtocolID",name:"Clinical Trial Protocol ID",vr:"LO",category:"Clinical Trial"},{tag:"0012,0021",keyword:"ClinicalTrialProtocolName",name:"Clinical Trial Protocol Name",vr:"LO",category:"Clinical Trial"},{tag:"0012,0030",keyword:"ClinicalTrialSiteID",name:"Clinical Trial Site ID",vr:"LO",category:"Clinical Trial"},{tag:"0012,0031",keyword:"ClinicalTrialSiteName",name:"Clinical Trial Site Name",vr:"LO",category:"Clinical Trial"},{tag:"0012,0040",keyword:"ClinicalTrialSubjectID",name:"Clinical Trial Subject ID",vr:"LO",category:"Clinical Trial"},{tag:"0012,0042",keyword:"ClinicalTrialSubjectReadingID",name:"Clinical Trial Subject Reading ID",vr:"LO",category:"Clinical Trial"},{tag:"0012,0050",keyword:"ClinicalTrialTimePointID",name:"Clinical Trial Time Point ID",vr:"LO",category:"Clinical Trial"},{tag:"0012,0051",keyword:"ClinicalTrialTimePointDescription",name:"Clinical Trial Time Point Description",vr:"ST",category:"Clinical Trial"},{tag:"0012,0060",keyword:"ClinicalTrialCoordinatingCenterName",name:"Clinical Trial Coordinating Center Name",vr:"LO",category:"Clinical Trial"},{tag:"0040,1101",keyword:"PersonIdentificationCodeSequence",name:"Person Identification Code Sequence",vr:"SQ",category:"Person Identification"},{tag:"0040,1102",keyword:"PersonAddress",name:"Person Address",vr:"ST",category:"Person Identification"},{tag:"0040,1103",keyword:"PersonTelephoneNumbers",name:"Person Telephone Numbers",vr:"LO",category:"Person Identification"},{tag:"6000,0010",keyword:"OverlayRows",name:"Overlay Rows",vr:"US",category:"Overlay"},{tag:"6000,0011",keyword:"OverlayColumns",name:"Overlay Columns",vr:"US",category:"Overlay"},{tag:"6000,0040",keyword:"OverlayType",name:"Overlay Type",vr:"CS",category:"Overlay"},{tag:"6000,0050",keyword:"OverlayOrigin",name:"Overlay Origin",vr:"SS",category:"Overlay"},{tag:"6000,0100",keyword:"OverlayBitsAllocated",name:"Overlay Bits Allocated",vr:"US",category:"Overlay"},{tag:"6000,0102",keyword:"OverlayBitPosition",name:"Overlay Bit Position",vr:"US",category:"Overlay"},{tag:"6000,3000",keyword:"OverlayData",name:"Overlay Data",vr:"OW",category:"Overlay"},{tag:"0028,1101",keyword:"RedPaletteColorLookupTableDescriptor",name:"Red Palette Color LUT Descriptor",vr:"US",category:"Palette Color LUT"},{tag:"0028,1102",keyword:"GreenPaletteColorLookupTableDescriptor",name:"Green Palette Color LUT Descriptor",vr:"US",category:"Palette Color LUT"},{tag:"0028,1103",keyword:"BluePaletteColorLookupTableDescriptor",name:"Blue Palette Color LUT Descriptor",vr:"US",category:"Palette Color LUT"},{tag:"0028,1201",keyword:"RedPaletteColorLookupTableData",name:"Red Palette Color LUT Data",vr:"OW",category:"Palette Color LUT"},{tag:"0028,1202",keyword:"GreenPaletteColorLookupTableData",name:"Green Palette Color LUT Data",vr:"OW",category:"Palette Color LUT"},{tag:"0028,1203",keyword:"BluePaletteColorLookupTableData",name:"Blue Palette Color LUT Data",vr:"OW",category:"Palette Color LUT"},{tag:"0028,3010",keyword:"VOILUTSequence",name:"VOI LUT Sequence",vr:"SQ",category:"VOI LUT"},{tag:"0028,3110",keyword:"SoftcopyVOILUTSequence",name:"Softcopy VOI LUT Sequence",vr:"SQ",category:"VOI LUT"},{tag:"003A,0004",keyword:"WaveformOriginality",name:"Waveform Originality",vr:"CS",category:"Waveform"},{tag:"003A,0005",keyword:"NumberOfWaveformChannels",name:"Number of Waveform Channels",vr:"US",category:"Waveform"},{tag:"003A,0010",keyword:"NumberOfWaveformSamples",name:"Number of Waveform Samples",vr:"UL",category:"Waveform"},{tag:"003A,001A",keyword:"SamplingFrequency",name:"Sampling Frequency",vr:"DS",category:"Waveform"},{tag:"5400,0100",keyword:"WaveformSequence",name:"Waveform Sequence",vr:"SQ",category:"Waveform"},{tag:"0018,1071",keyword:"RadiopharmaceuticalRoute",name:"Radiopharmaceutical Route",vr:"LO",category:"Nuclear Medicine / PET"},{tag:"0018,1072",keyword:"RadiopharmaceuticalStartTime",name:"Radiopharmaceutical Start Time",vr:"TM",category:"Nuclear Medicine / PET"},{tag:"0018,1074",keyword:"RadionuclideTotalDose",name:"Radionuclide Total Dose",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0018,1075",keyword:"RadionuclideHalfLife",name:"Radionuclide Half Life",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0018,1076",keyword:"RadionuclidePositronFraction",name:"Radionuclide Positron Fraction",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,0016",keyword:"RadiopharmaceuticalInformationSequence",name:"Radiopharmaceutical Information Sequence",vr:"SQ",category:"Nuclear Medicine / PET"},{tag:"0054,0300",keyword:"RadionuclideCodeSequence",name:"Radionuclide Code Sequence",vr:"SQ",category:"Nuclear Medicine / PET"},{tag:"0054,0400",keyword:"ImageID",name:"Image ID",vr:"SH",category:"Nuclear Medicine / PET"},{tag:"0018,5010",keyword:"TransducerData",name:"Transducer Data",vr:"LO",category:"Ultrasound"},{tag:"0018,5020",keyword:"ProcessingFunction",name:"Processing Function",vr:"LO",category:"Ultrasound"},{tag:"0018,6011",keyword:"SequenceOfUltrasoundRegions",name:"Sequence of Ultrasound Regions",vr:"SQ",category:"Ultrasound"},{tag:"0018,6012",keyword:"RegionSpatialFormat",name:"Region Spatial Format",vr:"US",category:"Ultrasound"},{tag:"0018,6014",keyword:"RegionDataType",name:"Region Data Type",vr:"US",category:"Ultrasound"},{tag:"0018,6018",keyword:"RegionLocationMinX0",name:"Region Location Min X0",vr:"UL",category:"Ultrasound"},{tag:"0018,601A",keyword:"RegionLocationMinY0",name:"Region Location Min Y0",vr:"UL",category:"Ultrasound"},{tag:"0018,601C",keyword:"RegionLocationMaxX1",name:"Region Location Max X1",vr:"UL",category:"Ultrasound"},{tag:"0018,601E",keyword:"RegionLocationMaxY1",name:"Region Location Max Y1",vr:"UL",category:"Ultrasound"},{tag:"0018,6024",keyword:"PhysicalUnitsXDirection",name:"Physical Units X Direction",vr:"US",category:"Ultrasound"},{tag:"0018,6026",keyword:"PhysicalUnitsYDirection",name:"Physical Units Y Direction",vr:"US",category:"Ultrasound"},{tag:"0018,602C",keyword:"PhysicalDeltaX",name:"Physical Delta X",vr:"DS",category:"Ultrasound"},{tag:"0018,602E",keyword:"PhysicalDeltaY",name:"Physical Delta Y",vr:"DS",category:"Ultrasound"},{tag:"0070,0080",keyword:"ContentLabel",name:"Content Label",vr:"CS",category:"Presentation State"},{tag:"0070,0081",keyword:"ContentDescription",name:"Content Description",vr:"LO",category:"Presentation State"},{tag:"0070,0082",keyword:"PresentationCreationDate",name:"Presentation Creation Date",vr:"DA",category:"Presentation State"},{tag:"0070,0083",keyword:"PresentationCreationTime",name:"Presentation Creation Time",vr:"TM",category:"Presentation State"},{tag:"0070,0084",keyword:"ContentCreatorName",name:"Content Creator Name",vr:"PN",category:"Presentation State"},{tag:"300A,0002",keyword:"RTPlanLabel",name:"RT Plan Label",vr:"SH",category:"Radiotherapy"},{tag:"300A,0003",keyword:"RTPlanName",name:"RT Plan Name",vr:"LO",category:"Radiotherapy"},{tag:"300A,0004",keyword:"RTPlanDescription",name:"RT Plan Description",vr:"ST",category:"Radiotherapy"},{tag:"300A,0006",keyword:"RTPlanDate",name:"RT Plan Date",vr:"DA",category:"Radiotherapy"},{tag:"300A,0007",keyword:"RTPlanTime",name:"RT Plan Time",vr:"TM",category:"Radiotherapy"},{tag:"300A,000C",keyword:"RTPlanGeometry",name:"RT Plan Geometry",vr:"CS",category:"Radiotherapy"},{tag:"300A,00B0",keyword:"BeamSequence",name:"Beam Sequence",vr:"SQ",category:"Radiotherapy"},{tag:"300A,0010",keyword:"DoseReferenceSequence",name:"Dose Reference Sequence",vr:"SQ",category:"Radiotherapy"},{tag:"3006,0002",keyword:"StructureSetLabel",name:"Structure Set Label",vr:"SH",category:"Radiotherapy"},{tag:"3006,0004",keyword:"StructureSetName",name:"Structure Set Name",vr:"LO",category:"Radiotherapy"},{tag:"3006,0008",keyword:"StructureSetDate",name:"Structure Set Date",vr:"DA",category:"Radiotherapy"},{tag:"3006,0009",keyword:"StructureSetTime",name:"Structure Set Time",vr:"TM",category:"Radiotherapy"},{tag:"3006,0020",keyword:"StructureSetROISequence",name:"Structure Set ROI Sequence",vr:"SQ",category:"Radiotherapy"},{tag:"0042,0011",keyword:"EncapsulatedDocument",name:"Encapsulated Document",vr:"OB",category:"Encapsulated Document"},{tag:"0042,0012",keyword:"MIMETypeOfEncapsulatedDocument",name:"MIME Type of Encapsulated Document",vr:"LO",category:"Encapsulated Document"},{tag:"0040,A030",keyword:"VerificationDateTime",name:"Verification DateTime",vr:"DT",category:"SR Document"},{tag:"0040,A050",keyword:"ContinuityOfContent",name:"Continuity of Content",vr:"CS",category:"SR Document"},{tag:"0040,A073",keyword:"VerifyingObserverSequence",name:"Verifying Observer Sequence",vr:"SQ",category:"SR Document"},{tag:"0040,A075",keyword:"VerifyingObserverName",name:"Verifying Observer Name",vr:"PN",category:"SR Document",phi:!0},{tag:"0040,A088",keyword:"VerifyingObserverIdentificationCodeSequence",name:"Verifying Observer Identification Code Sequence",vr:"SQ",category:"SR Document"},{tag:"0040,A123",keyword:"PersonName",name:"Person Name",vr:"PN",category:"SR Document",phi:!0},{tag:"0040,A491",keyword:"CompletionFlag",name:"Completion Flag",vr:"CS",category:"SR Document"},{tag:"0040,A492",keyword:"CompletionFlagDescription",name:"Completion Flag Description",vr:"LO",category:"SR Document"},{tag:"0040,A493",keyword:"VerificationFlag",name:"Verification Flag",vr:"CS",category:"SR Document"},{tag:"0008,9205",keyword:"PixelPresentation",name:"Pixel Presentation",vr:"CS",category:"General Image"},{tag:"0010,0022",keyword:"TypeOfPatientID",name:"Type of Patient ID",vr:"CS",category:"Patient"},{tag:"0010,1002",keyword:"OtherPatientIDsSequence",name:"Other Patient IDs Sequence",vr:"SQ",category:"Patient",phi:!0},{tag:"0018,0031",keyword:"Radiopharmaceutical",name:"Radiopharmaceutical",vr:"LO",category:"Nuclear Medicine / PET"},{tag:"0018,0071",keyword:"AcquisitionTerminationCondition",name:"Acquisition Termination Condition",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0018,0073",keyword:"AcquisitionStartCondition",name:"Acquisition Start Condition",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0018,0074",keyword:"AcquisitionStartConditionData",name:"Acquisition Start Condition Data",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0018,0075",keyword:"AcquisitionTerminationConditionData",name:"Acquisition Termination Condition Data",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0018,1016",keyword:"SecondaryCaptureDeviceManufacturer",name:"Secondary Capture Device Manufacturer",vr:"LO",category:"General Equipment"},{tag:"0018,1018",keyword:"SecondaryCaptureDeviceManufacturerModelName",name:"Secondary Capture Device Manufacturer\u2019s Model Name",vr:"LO",category:"General Equipment"},{tag:"0018,1019",keyword:"SecondaryCaptureDeviceSoftwareVersions",name:"Secondary Capture Device Software Versions",vr:"LO",category:"General Equipment"},{tag:"0018,1060",keyword:"TriggerTime",name:"Trigger Time",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0018,1061",keyword:"TriggerSourceOrType",name:"Trigger Source or Type",vr:"LO",category:"Nuclear Medicine / PET"},{tag:"0018,1063",keyword:"FrameTime",name:"Frame Time",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0018,1078",keyword:"RadiopharmaceuticalStartDateTime",name:"Radiopharmaceutical Start DateTime",vr:"DT",category:"Nuclear Medicine / PET"},{tag:"0018,1083",keyword:"IntervalsAcquired",name:"Intervals Acquired",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0018,1084",keyword:"IntervalsRejected",name:"Intervals Rejected",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0018,1147",keyword:"FieldOfViewShape",name:"Field of View Shape",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0018,1149",keyword:"FieldOfViewDimensions",name:"Field of View Dimension(s)",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0018,1181",keyword:"CollimatorType",name:"Collimator/grid Type",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0018,1242",keyword:"ActualFrameDuration",name:"Actual Frame Duration",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0018,A001",keyword:"ContributingEquipmentSequence",name:"Contributing Equipment Sequence",vr:"SQ",category:"General Equipment"},{tag:"0020,1208",keyword:"NumberOfStudyRelatedInstances",name:"Number of Study Related Instances",vr:"IS",category:"General Study"},{tag:"0028,0051",keyword:"CorrectedImage",name:"Corrected Image",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0040,0008",keyword:"ScheduledProtocolCodeSequence",name:"Scheduled Protocol Code Sequence",vr:"SQ",category:"Procedure & Request"},{tag:"0040,0555",keyword:"AcquisitionContextSequence",name:"Acquisition Context Sequence",vr:"SQ",category:"Procedure & Request"},{tag:"0040,1008",keyword:"ConfidentialityCode",name:"Confidentiality Code",vr:"LO",category:"Procedure & Request"},{tag:"0054,0011",keyword:"NumberOfEnergyWindows",name:"Number of Energy Windows",vr:"US",category:"Nuclear Medicine / PET"},{tag:"0054,0012",keyword:"EnergyWindowInformationSequence",name:"Energy Window Information Sequence",vr:"SQ",category:"Nuclear Medicine / PET"},{tag:"0054,0013",keyword:"EnergyWindowRangeSequence",name:"Energy Window Range Sequence",vr:"SQ",category:"Nuclear Medicine / PET"},{tag:"0054,0014",keyword:"EnergyWindowLowerLimit",name:"Energy Window Lower Limit",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,0015",keyword:"EnergyWindowUpperLimit",name:"Energy Window Upper Limit",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,0021",keyword:"NumberOfDetectors",name:"Number of Detectors",vr:"US",category:"Nuclear Medicine / PET"},{tag:"0054,0081",keyword:"NumberOfSlices",name:"Number of Slices",vr:"US",category:"Nuclear Medicine / PET"},{tag:"0054,0101",keyword:"NumberOfTimeSlices",name:"Number of Time Slices",vr:"US",category:"Nuclear Medicine / PET"},{tag:"0054,0202",keyword:"TypeOfDetectorMotion",name:"Type of Detector Motion",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0054,0304",keyword:"RadiopharmaceuticalCodeSequence",name:"Radiopharmaceutical Code Sequence",vr:"SQ",category:"Nuclear Medicine / PET"},{tag:"0054,0410",keyword:"PatientOrientationCodeSequence",name:"Patient Orientation Code Sequence",vr:"SQ",category:"Nuclear Medicine / PET"},{tag:"0054,0412",keyword:"PatientOrientationModifierCodeSequence",name:"Patient Orientation Modifier Code Sequence",vr:"SQ",category:"Nuclear Medicine / PET"},{tag:"0054,0414",keyword:"PatientGantryRelationshipCodeSequence",name:"Patient Gantry Relationship Code Sequence",vr:"SQ",category:"Nuclear Medicine / PET"},{tag:"0054,0501",keyword:"ScanProgressionDirection",name:"Scan Progression Direction",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0054,1000",keyword:"SeriesType",name:"Series Type",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0054,1001",keyword:"Units",name:"Units",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0054,1002",keyword:"CountsSource",name:"Counts Source",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0054,1004",keyword:"ReprojectionMethod",name:"Reprojection Method",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0054,1100",keyword:"RandomsCorrectionMethod",name:"Randoms Correction Method",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0054,1101",keyword:"AttenuationCorrectionMethod",name:"Attenuation Correction Method",vr:"LO",category:"Nuclear Medicine / PET"},{tag:"0054,1102",keyword:"DecayCorrection",name:"Decay Correction",vr:"CS",category:"Nuclear Medicine / PET"},{tag:"0054,1103",keyword:"ReconstructionMethod",name:"Reconstruction Method",vr:"LO",category:"Nuclear Medicine / PET"},{tag:"0054,1104",keyword:"DetectorLinesOfResponseUsed",name:"Detector Lines of Response Used",vr:"LO",category:"Nuclear Medicine / PET"},{tag:"0054,1105",keyword:"ScatterCorrectionMethod",name:"Scatter Correction Method",vr:"LO",category:"Nuclear Medicine / PET"},{tag:"0054,1200",keyword:"AxialAcceptance",name:"Axial Acceptance",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,1201",keyword:"AxialMash",name:"Axial Mash",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0054,1202",keyword:"TransverseMash",name:"Transverse Mash",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0054,1210",keyword:"CoincidenceWindowWidth",name:"Coincidence Window Width",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,1300",keyword:"FrameReferenceTime",name:"Frame Reference Time",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,1310",keyword:"PrimaryPromptsCountsAccumulated",name:"Primary (Prompts) Counts Accumulated",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0054,1311",keyword:"SecondaryCountsAccumulated",name:"Secondary Counts Accumulated",vr:"IS",category:"Nuclear Medicine / PET"},{tag:"0054,1320",keyword:"SliceSensitivityFactor",name:"Slice Sensitivity Factor",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,1321",keyword:"DecayFactor",name:"Decay Factor",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,1322",keyword:"DoseCalibrationFactor",name:"Dose Calibration Factor",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,1323",keyword:"ScatterFractionFactor",name:"Scatter Fraction Factor",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,1324",keyword:"DeadTimeFactor",name:"Dead Time Factor",vr:"DS",category:"Nuclear Medicine / PET"},{tag:"0054,1330",keyword:"ImageIndex",name:"Image Index",vr:"US",category:"Nuclear Medicine / PET"}],zn=new Map,ke=new Map;function sn(e){return e.toLowerCase().replace(/[^a-z0-9]/g,"")}for(let e of K0){zn.set(e.tag,e),ke.set(sn(e.keyword),e);let n=sn(e.name);ke.has(n)||ke.set(n,e)}var ln=new Set(["AE","AS","AT","CS","DA","DS","DT","FL","FD","IS","LO","LT","OB","OD","OF","OL","OV","OW","PN","SH","SL","SQ","SS","ST","SV","TM","UC","UI","UL","UN","UR","US","UT","UV"]);function Q(e){return zn.get(e)}function $n(e){let n=sn(e);if(n)return ke.get(n)}function ce(e){let n=Number.parseInt(e,16);return Number.isFinite(n)&&n%2===1&&n!==1&&n!==3&&n!==5&&n!==7}function jn(e){let n=Q(e);if(n)return{keyword:n.keyword,name:n.name,vr:n.vr,category:n.category,phi:!!n.phi};let[t]=e.split(",");return t&&ce(t)?{keyword:"",name:"Private tag",vr:"",category:cn,phi:!1}:{keyword:"",name:"Unknown tag",vr:"",category:"Other (not in dictionary)",phi:!1}}var mn={"1.2.840.113681":`0019xx10 ST CR Image Params Common
0019xx11 ST CR Image IP Params Single
0019xx12 ST CR Image IP Params Left
0019xx13 ST CR Image IP Params Right`,"1.2.840.113708.794.1.1.2.0":`0087xx10 CS Media Type
0087xx20 CS Media Location
0087xx30 ST Storage File ID
0087xx40 DS Study or Image Size in MB
0087xx50 IS Estimated Retrieve Time`,"2.16.840.1.114059.1.1.6.1.50.1":`0029xx20 LT Description
0029xx21 ST Orientation
0029xx22 ST Parameter 1
0029xx23 ST Parameter 2
0029xx24 LO Teeth
0029xx25 LO Jaw
0029xx26 LO Quadrant
0029xx27 LO CRC`,"A.L.I. Technologies, Inc.":`3711xx01 LO Filename
3711xx02 OB Data Blob of a Visit
3711xx03 US Revision Number
3711xx04 UL Unix Timestamp
3711xx05 IS Bag ID
3711xx0C UI Original Study UID
3711xx0D US Overlay Grayscale Value
3711xx0E CS Anonymization Status`,"Acuson X500":`0009xx20 UN (a)View Name
0009xx2A UN View List
0011xx10 UN Siemens Medical
0011xx11 UN DIMAQ Software
0011xx20 UN Private Data
0011xx21 UN Private Data
0013xx10 UN Siemens Medical
0013xx11 UN DIMAQ Software
0013xx20 UN Private Data
0015xx10 UN Siemens Medical
0015xx11 UN DIMAQ Software
0015xx20 UN Private Data
0017xx10 UN Siemens Medical
0017xx11 UN DIMAQ Software
0017xx20 UN Private Data
0019xx20 UN Import Structured`,"ACUSON: 1.2.840.11386.1.0":`7FDFxx00 IS Lossy Compression Ratio
7FDFxx01 US Image Format
7FDFxx02 US Acuson Region Type
7FDFxx0B UL Acuson Image Apex X
7FDFxx0C UL Acuson Image Apex Y
7FDFxx0D IS B-Color-On Flag`,"ACUSON:1.2.840.113680.1.0:0921":`0009xx20 UN View Name
0009xx2A UN View List`,"ACUSON:1.2.840.113680.1.0:7f10":`7FDFxx00 UN Lossy Compression Ratio
7FDFxx01 UN Image Format
7FDFxx02 UN Acuson Region Type
7FDFxx0B UN Acuson Image Apex X
7FDFxx0C UN Acuson Image Apex Y
7FDFxx0D UN B-Color-On Flag
7FDFxx0E UN Acuson Mechanical Apex X
7FDFxx0F UN Acuson Mechanical Apex Y
7FDFxx10 UN Acquisition Type:
7FDFxx18 UN Transformation Matrix Sequence
7FDFxx20 UN Left angle
7FDFxx22 UN Right angle
7FDFxx24 UN Color Map Family
7FDFxx25 UN Full Colormap.
7FDFxx26 UN Color Invert
7FDFxx27 UN Color Baseline
7FDFxx28 UN CD Color Mix Points X1
7FDFxx29 UN CD Color Mix Points Y1
7FDFxx2A UN CD Color Mix Points X2
7FDFxx2B UN CD Color Mix Points Y2
7FDFxx2C UN Color Accent
7FDFxx30 UN Persistence SQ
7FDFxx31 UN Persistence Mode
7FDFxx32 UN Persistence Coefficient Mode
7FDFxx33 UN Alpha coefficient
7FDFxx34 UN Gamma coefficient
7FDFxx35 UN Persistence Time Flag
7FDFxx36 UN Persistence adaptive flag
7FDFxx37 UN Persistence Frame Rate
7FDFxx38 UN Persistence ID
7FDFxx40 UN Observation Date Time SQ
7FDFxx50 UN Capture Type Name
7FDFxx52 UN Capture Type Number
7FDFxx54 UN Number of Capture Types
7FDFxx60 UN CD Steering Angle
7FDFxx61 UN CD PRI
7FDFxx62 UN CD Dynamic Range
7FDFxx63 UN CD Velocity Scale Min
7FDFxx64 UN CD Velocity Scale Max
7FDFxx65 UN CD Color Mode
7FDFxx66 UN CD Frequency
7FDFxx67 UN CD Balance
7FDFxx68 UN CD Delta
7FDFxx69 UN CD Pan Box Min X0
7FDFxx6A UN CD Pan Box Min Y0
7FDFxx6B UN CD Pan Box Min X1
7FDFxx6C UN CD Pan Box Min Y1
7FDFxx6D UN CPS Map Type
7FDFxx6E UN CPS Map Data
7FDFxx6F UN CPS Balance Setting
7FDFxx70 UN 3DCard Step Angle
7FDFxx71 UN 3DCard Xdcr Angle
7FDFxx72 UN B-mode Frequency
7FDFxx73 UN B-mode Dynamic Range
7FDFxx74 UN B-mode Frame Rate
7FDFxx75 UN B-mode Space Time
7FDFxx76 UN B-mode Persistence
7FDFxx77 UN B-mode Display Depth Start
7FDFxx78 UN B-mode Display Depth End
7FDFxx79 UN B-mode Res Mode
7FDFxx7A UN B-mode Preset Application
7FDFxx7B UN Image Spec Name
7FDFxx7C UN B Preset Image Look
7FDFxx7D UN B-mode Post Processing
7FDFxx7E UN B Edge
7FDFxx7F UN B Delta
7FDFxx80 UN B-mode 1D Post Processing Curve
7FDFxx81 UN B-mode Delta (ECRI) Map Diagonal
7FDFxx82 UN Bytes Per Timestamp
7FDFxx83 UN Microseconds in unit timestamp
7FDFxx84 UN Start Stopwatch Timestamp
7FDFxx85 UN Acoustic Frame Timestamp
7FDFxx86 UN R-Wave Timestamp
7FDFxx87 UN Last Destruction Timestamp
7FDFxx88 UN Pixels Per Second
7FDFxx89 UN ECG Reference Timestamp
7FDFxx8A UN ECG Sampling Interval (milliseconds)
7FDFxx8B UN ECG Sample Count
7FDFxx8C UN ECG Sample Size
7FDFxx8D UN ECG Data Value
7FDFxx8E UN Contrast/Active Image Indicator
7FDFxx8F UN Live Dual Mode Indicator
7FDFxx90 UN 3DCard Clipset ID
7FDFxx91 UN 3DCard HRWave Min
7FDFxx92 UN 3DCard HRWave Max
7FDFxx93 UN Perspective Capture Type
7FDFxxF1 UN Trigger Mask.
7FDFxxF2 UN Study Directory
7FDFxxF3 UN Last Modify Date
7FDFxxF4 UN Last Modify Time
7FDFxxF5 UN Teaching Study
7FDFxxF6 UN Series Base UID`,"ACUSON:1.2.840.113680.1.0:7ffe":"7FDFxx00 UN Data Padding",ADAC_IMG:`0019xx02 IS Ver200 ADAC Pegasys File Size
0019xx10 LO ADAC Header Signature
0019xx11 US Number of ADAC Headers
0019xx12 IS ADAC Header/Image Sizes
0019xx20 OB ADAC Pegasys Headers
0019xx21 US Ver200 Number of ADAC Headers
0019xx41 IS Ver200 ADAC Header/Image Size
0019xx61 OB Ver200 ADAC Pegasys Headers
7043xx00 SH Cardiac Stress State
7043xx10 LO Philips NM Private Group`,AGFA:`0019xx10 SH Private Identification Code
0019xx11 LO Identification Data (Note 2)
0019xx13 LO Sensitometry Name
0019xx14 ST Window/Level List (Note 3)
0019xx15 LO Dose Monitoring List
0019xx16 LO Other Info (Note 5)
0019xx1A LO Clipped Exposure Deviation
0019xx1B LO Logarithmic PLT Full Scale
0019xx60 US Total number of series
0019xx61 SH Session Number
0019xx62 SH ID Station name
0019xx65 US Number of images in study to be transmitted (only sent with autoverify: on)
0019xx70 US Total number of images
0019xx80 ST Geometrical Transformations
0019xx81 ST Roam Origin
0019xx82 US Zoom factor
0019xx93 CS Status`,"Agfa ADC NX":`0019xxF5 CS Cassette Orientation
0019xxF6 DS Plate Sensitivity
0019xxF7 DS Plate Erasability`,AGFA_ADC_Compact:`0019xx05 ST Data stream from cassette
0019xx10 LO Private Identification Code
0019xx30 ST Set of destination types
0019xx40 ST Set of destination Ids
0019xx50 ST Set of processing codes
0019xx60 US Number of series in study
0019xx61 US Session Number
0019xx62 SH ID station name
0019xx70 US Number of images in series
0019xx71 US Break condition
0019xx72 US Wait (or Hold) flag
0019xx73 US ScanRes flag
0019xx74 SH Operation code
0019xx95 CS Image quality`,"AMI Annotations_01":"3101xx10 SQ AMI Annotation Sequence (RET)","AMI Annotations_02":"3101xx20 SQ AMI Annotation Sequence (RET)","AMI ImageContext_01":`3109xx10 CS AMI Window Invert (RET)
3109xx20 IS AMI Window Center (RET)
3109xx30 IS AMI Window Widith (RET)
3109xx40 CS AMI Pixel Aspect Ratio Swap (RET)
3109xx50 CS AMI Enable Averaging (RET)
3109xx60 CS AMI Quality (RET)
3109xx70 CS AMI Viewport Annotation Level (RET)
3109xx80 CS AMI Show Image Annotation (RET)
3109xx90 CS AMI Show Image Overlay (RET)`,"AMI ImageContextExt_01":`3107xxA0 CS AMI Window Function (RET)
3107xxB0 DS AMI Window Slope (RET)`,"AMI ImageTransform_01":`3107xx10 DS AMI Transformation Matrix (RET)
3107xx20 DS AMI Center Offset (RET)
3107xx30 DS AMI Magnification (RET)
3107xx40 CS AMI Magnification Type (RET)
3107xx50 DS AMI Displayed Area (RET)
3107xx60 DS AMI Calibration Factor (RET)`,"AMI Sequence Annotations_01":`3103xx10 CS AMI Annotation Sequence (RET)
3103xx20 UI AMI Annotation UID (RET)
3103xx30 US AMI Annotation Color (RET)
3103xx40 FD FontSize
3103xx50 CS AMI Annotation Line Style (RET)
3103xx60 SQ AMI Annotation Elements (RET)
3103xx70 SH AMI Annotation Label (RET)
3103xx80 PN AMI Annotation Creator (RET)
3103xx90 PN AMI Annotation Modifiers (RET)
3103xxA0 DA AMI Annotation Creation Date (RET)
3103xxB0 TM AMI Annotation Creation Time (RET)
3103xxC0 DA AMI Annotation Modification Dates (RET)
3103xxD0 TM AMI Annotation Modification Times (RET)
3103xxE0 US AMI Annotation Frame Number (RET)`,"AMI Sequence Annotations_02":`3103xx10 CS AMI Annotation Sequence (RET)
3103xx20 UI AMI Annotation UID (RET)
3103xx30 US AMI Annotation Color (RET)
3103xx50 CS AMI Annotation Line Style (RET)
3103xx60 SQ AMI Annotation Elements (RET)
3103xx70 SH AMI Annotation Label (RET)
3103xx80 PN AMI Annotation Creator (RET)
3103xx90 PN AMI Annotation Modifiers (RET)
3103xxA0 DA AMI Annotation Creation Date (RET)
3103xxB0 TM AMI Annotation Creation Time (RET)
3103xxC0 DA AMI Annotation Modification Dates (RET)
3103xxD0 TM AMI Annotation Modification Times (RET)
3103xxE0 US AMI Annotation Frame Number (RET)`,"AMI Sequence AnnotElements_01":`3105xx10 DS AMI Annotation Element Position
3105xx20 LT AMI Annotation Element Text`,"AMI StudyExtensions_01":"3111xx01 UL AMI Last Released Annot Label (RET)",APEX_PRIVATE:`0027xx10 LO Private Creator
0027xx11 DS Bed Position`,"Applicare/Centricity Radiology Web/Version 1.0":`4109xx01 SH Mammography Laterality
4109xx02 SH Mammography View Name
4109xx03 SH Mammography View Modifier`,"Applicare/Centricity Radiology Web/Version 2.0":`4111xx01 CS Secondary Spine Label
4111xx02 IS Additional tags for Presentation State`,"Applicare/Print/Version 5.1":`4101xx01 UL <internal
4101xx02 SQ <internal
4101xx03 LO <internal
4101xx04 UL <internal
4101xx05 FD <internal
4101xx06 US <internal
4101xx07 US <internal
4101xx08 US <internal
4101xx09 US <internal`,"Applicare/RadStore/Version 1.0":`3113xx01 SL OBSOLETE
3113xx02 SL Id1
3113xx03 SL Id2
3113xx04 SL Id3
3113xx11 LO OBSOLETE
3113xx12 CS State
3113xx13 DT DateLastModified
3113xx14 DT DateLastAccessed
3113xx15 CS OBSOLETE
3113xx16 FD ByteSize
3113xx17 LO LibraryId
3113xx18 LO Pathnames
3113xx19 LO DriverPath
3113xx1A LO Source
3113xx1B LO Destination
3113xx1C SL MediumId
3113xx1D LO ArchiveId
3113xx1E LO Origin
3113xx21 SL Version
3113xx22 SL OBSOLETE
3113xx23 ST InstanceFileLocation
3113xx31 IS OBSOLETE
3113xx32 IS OBSOLETE
3113xx33 IS OBSOLETE
3113xx35 LO ImageMediumLocation
3113xx36 LO ImageMediumLabel
3113xx37 CS ImageMediumState
3113xx38 LO SeriesMediumLocation
3113xx39 LO SeriesMediumLabel
3113xx3A CS SeriesMediumState
3113xx3B LO StudyMediumLocation
3113xx3C LO StudyMediumLabel
3113xx3D CS StudyMediumState
3113xx52 CS StudyState
3113xx53 CS SeriesState
3113xx55 CS ImageStateText
3113xx56 CS SeriesStateText
3113xx57 CS StudyStateText
3113xx60 DT Expiration
3113xx69 AT DeletedTags`,"Applicare/RadWorks/Version 5.0":`3109xx01 ST <internal
3109xx02 SH NEW/SEEN Status
3109xx03 CS Delete Lock
3109xx04 CS <internal
3109xx05 CS <internal
3109xx06 CS <internal
3109xx07 UL <internal
3109xx08 LO Receive Origin
3109xx09 LO Folder
3109xx0A DA Receive Date
3109xx0B TM Receive Time
3109xx0C CS Prior
3109xx0D CS STAT Study
3109xx0E CS <internal
3109xx10 CS <internal
3109xx11 LO <internal
3109xx12 LO <internal
3109xx13 DA <internal
3109xx14 TM <internal
3109xx19 LO <internal
3109xx20 UI <internal
3109xx21 CS <internal
3109xx22 AE <internal
3109xx23 US <internal
3109xx24 LO <internal
3109xx25 LO <internal
3109xx26 UI <internal
3109xx27 SQ <internal
3109xx28 LO <internal
3109xx29 LO <internal
3109xx2A LO Send Flag
3109xx2B LO Print Flag
3109xx2C LO Archive Flag
3109xx30 LO <internal
3109xx31 CS <internal
3109xx32 CS <internal
3109xx33 CS Request Storage Commitment
3109xx34 CS Requested Compression
3109xx35 SQ <internal
3109xx36 LO <internal
3109xx37 UI <internal
3109xx38 SH <internal
3109xx39 SH <internal
3109xx40 IS <internal
3109xx41 CS <internal
3109xx42 CS <internal
3109xx43 CS Archive Status
3109xxEE UI <internal
3109xxEF CS <internal`,"Applicare/RadWorks/Version 6.0":`4103xx01 AT Internal: non-existent tags
4103xx02 UI Internal: non-existent objects
4105xx01 CS Annotation Type
4105xx02 DS Annotation Value
4105xx03 UI Cutline Image UID
4105xx04 UI Cutline Set UID
4105xx05 US Annotation Color
4105xx06 CS Annotation Line Style
4105xx07 SH Annotation Label
4105xx08 PN Annotation Creator
4105xx09 DA Annotation Creation Date
4105xx0A TM Annotation Creation Time
4105xx0B SQ Annotation Modification Sequence
4105xx0C PN Annotation Modifier
4105xx0D DA Annotation Modification Date
4105xx0E TM Annotation Modification Time
4105xx0F LO Palette Color LUT Name
4105xx10 US Annotation Number
4107xx01 SQ Requested Palette Color LUT`,"Applicare/RadWorks/Version 6.0/Summary":`3109xx11 ST Receive Origin Description
3109xx12 ST Receive Origin Description`,"Applicare/Workflow/Version 1.0":`3113xx01 CS <internal
3113xx10 SH <internal
3113xx11 SH <internal
3113xx12 LO <internal
3113xx15 SH <internal
3113xx16 SH <internal
3113xx17 LO <internal
3113xx20 SH <internal
3113xx21 SH <internal
3113xx22 LO <internal
3113xx25 SH <internal
3113xx26 SH <internal
3113xx27 LO <internal
3113xx30 UI <internal
3113xx31 UI <internal
3113xxE0 CS <internal
3113xxE1 CS <internal
3113xxE2 CS <internal`,"ATL HDI V1.0":`0009xx00 UN Private
0009xx10 UN Private
0009xx20 UN Private
0009xx30 UN Private
0009xx40 UN Private
0009xx50 UN Private
0009xx60 UN Private
0009xx70 UN Private
0009xx80 UN Private
0009xx90 UN Private
0009xx91 UN Private
0029xx30 UN Loop Mode
0029xx31 UN Trigger mode
0029xx32 UN Number of Loops
0029xx33 UN Loop Indexes
0029xx34 UN Loop Heart Rates
0029xx35 UN Medications`,"ATL PRIVATE TAGS":`0029xx30 UL Loop Mode
0029xx31 UL Trigger mode
0029xx32 UL Number of Loops
0029xx33 DS Loop Indexes
0029xx34 DS Loop Heart Rates
0029xx35 LO Medications`,BioPri3D:`001110xx UN Private Segmentation Data
006310xx UN Private Creator`,BrainLAB_BeamProfile:`3411xx01 SQ Beam Profile Sequence
3411xx02 IS Beam Profile Number
3411xx03 SQ Beam Parameter Sequence
3411xx04 UT Parameter Description
3411xx05 OB Parameter Data
3411xx06 IS Referenced Beam Profile Number`,BrainLAB_Conversion:`0009xx01 LO Export Platform Name
0009xx02 OB Export Platform Data`,BrainLAB_PatientSetup:`3273xx00 DS Isocenter Position
3273xx01 CS Patient Position`,"BRIT Systems, Inc.":`0021xx00 SQ Person Information Sequence
0021xx01 LO Person ID
0021xx02 PN Person Name
0021xx03 LO Person Role
0021xx04 SH Person Home Phone
0021xx05 SH Person Work Phone
0021xx06 SH Person Cell Phone
0021xx07 SH Person Pager Phone
0021xx08 SH Person Fax Phone
0021xx09 LO Person EMail
0021xx0A ST Person Address
0021xx0B LO Person Password
0021xx0C SH Person Emergency Phone
0021xx0D LO Physician ID
0021xx11 LO Original Patient ID
0021xx12 UI Original Study Instance UID
0021xx13 UI Original Series Instance UID
0021xx14 LO Master Accession Number
0021xx15 LO Order Category
0021xx16 LO Patient ICN
0021xx17 LO Patient DFS
0021xx18 LO Patient Class
0021xx19 LO Patient Type
0021xx1F LT Generic String
0021xx20 LO QC Study Assigned By
0021xx21 LO QC Study Split By
0021xx22 LO QC Study Moved By
0021xx23 LO QC Study Edited By
0021xx24 LO QC Series Split By
0021xx25 LO QC Series Moved By
0021xx26 LO QC Series Edited By
0021xx27 LO QC Image Moved By
0021xx28 LO QC Image Edited By
0021xx30 LO QC Done Time
0021xx31 LO QC Last Modification Time
0021xx32 LO QC Image Accepted By
0021xx33 LO QC Image Rejected By
0021xx34 DA QC Done Date
0021xx50 LO QC Deletion Requested
0021xx90 AE Original Sender AE Title
0021xx91 LO Software Title
0021xx92 SH Software Version
0021xx93 LO Serial Number
0021xxA0 SQ Object Action Sequence
0021xxA1 ST Object Action
0021xxA2 DA Object Action Date
0021xxA3 TM Object Action Time
0021xxA5 AE Local AE Title
0021xxA6 SH Local IP Address
0021xxA7 AE Remote AE Title
0021xxA8 SH Remote IP Address`,CAMTRONICS:`0029xx10 LT Commentline
0029xx20 DS Edge Enhancement Coefficient
0029xx50 LT Scene Text
0029xx60 LT Image Text
0029xx70 IS Pixel Shift Horizontal
0029xx80 IS Pixel Shift Vertical`,"Canon Inc.":`0019xx10 OB Canon Internal Data 1
0019xx60 US Performed number of series
0019xx70 US Performed number of images
0019xx7F OB Canon Internal Data 111`,CANON_MEC_MR3:`00290001 SQ Other Private Data
00290090 OB Reversed EVRLE DataSet
700D0000 DS Scale Factor
700D0005 DS FOV
700D000C CS Receiver Gain Correction Check Flag
700D0020 SH Identification Flag of 3D GDC`,"CANON_MEC_MR3^10":`700D0010 DS 2nd Flip Angle [degree]
700D0011 US Acquisition Inner Matrix
700D0012 US MP2RAGE Flag
700D0013 FL Inversion efficiency of inversion recovery pulse
700D0014 SL Number of dummy shot
700D0015 FL FFE total repetition time[s]
700D0016 LO PAS Name
700D0017 LT Intended Processing
700D0018 SS Scanned Orientation IDs
700D0019 OB PAS Reproduct Information
700D001A DS ASTAR Inversion Time
700D001B DS Saturation Recovery Time`,"CARDIO-D.R. 1.0":`0009xx00 UL File Location
0009xx01 UL File Size
0009xx40 SQ Alternate Image Sequence
0019xx00 CS Image Blanking Shape
0019xx02 IS Image Blanking Left Vertical Edge
0019xx04 IS Image Blanking Right Vertical Edge
0019xx06 IS Image Blanking Upper Horizontal Edge
0019xx08 IS Image Blanking Lower Horizontal Edge
0019xx10 IS Center Of Circular Image Blanking
0019xx12 IS Radius Of Circular Image Blanking
0019xx30 UL Maximum Frame Size
0021xx13 IS Image Sequence Number
0029xx00 SQ Standard Edge Enhancement Sequence
0029xx01 US Convolution Kernel Size
0029xx02 US Convolution Kernel Coefficients
0029xx03 FL Edge Enhancement Gain`,"CARDIO-SMS 1.0":`0009xx02 OB Private Data
0009xx03 OB Private Data
0009xx04 OB Private Data
0009xx05 OB Private Data
0009xx06 OB Private Data
0009xx08 OB ACOM flags
0009xx0A UN Private Data
0009xx0B UN Private Data
0009xx0C UN Private Data
0029xx80 SQ Private Data
0031xx01 UN Private Data stream`,"CEMAX-ICON":`0019xx00 LT CR Processing Parameters
0019xx10 LO CR Exposure Menu Code
0019xx20 LO CR Exposure Menu String
0019xx30 LO CR EDR Mode
0019xx40 LO CR Latitude
0019xx50 LO CR Group Number
0019xx60 LO CR Equipment ID
0019xx70 LO CR Image Serial Number
0019xx80 LO CR Bar Code Number
0019xx90 LO CR Film Output Exposure
0029xx00 LO Key Image
0029xx10 LT Note
0029xx20 SQ Annotation Sequence
0029xx30 IS X Start Position
0029xx40 IS Y Start Position
0029xx50 IS X End Position
0029xx60 IS Y End Position
0029xx70 LO Annotation Text
0029xx80 IS Which Marker
0029xx90 SQ Annotation Sequence
0029xx91 IS X Coordinates
0029xx92 IS Y Coordinates
0029xx93 IS Annotation Type
0029xx94 IS Number of points
0029xx95 IS Fill Type
3033xx00 CS Study Priority Status`,"DicomUtils 20100512":"00090001 SQ DICOMUTILS_PROCESSING_METHODS","DIDI TO PCR 1.1":`0019xx00 LT Post Mode String
0019xx01 LT Post Data
0019xx10 LT Image Header
0019xx22 LO Route AET
0019xx23 DS PCR Print Scale
0019xx24 ST PCR Print Job End
0019xx25 IS PCR No Film Copies
0019xx26 IS PCR Film Layout Position
0019xx27 ST PCR Print Report Name
0019xx70 ST RAD Protocol Printer
0019xx71 ST RAD Protocol Medium
0019xx80 LO Original Filename
0019xx81 SH Filter Type
0019xx82 LT Stitching
0019xx89 IS Exposure Index
0019xx8A IS Collimator X
0019xx8B IS Collimator Y
0019xx8C LO Print Marker
0019xx8D LO RGDV Name
0019xx8E LO Acqd Sensitivity
0019xx8F LO Processing Category
0019xx90 LO Unprocessed Flag
0019xx91 DS Key Values
0019xx92 LO Destination Postprocessing Function
0019xxA0 LO Version
0019xxA1 LO Ranging Mode
0019xxA2 DS Abdomen Brightness
0019xxA3 DS Fixed Brightness
0019xxA4 DS Detail Contrast
0019xxA5 DA Contrast Balance
0019xxA6 DS Structure Boost
0019xxA7 DS Structure Preference
0019xxA8 DS Noise Robustness
0019xxA9 DS Noise Dose Limit
0019xxAA DS Noise Dose Step
0019xxAB DS Noise Frequency Limit
0019xxAC DS Weak Contrast Limit
0019xxAD DS Strong Contrast Limit
0019xxAE DS Structure Boost Offset
0019xxAF LO Smooth Gain
0019xxB0 LO Measure Field 1
0019xxB1 LO Measure Field 2
0019xxB2 IS Key Percentile 1
0019xxB3 IS Key Percentile 2
0019xxB4 IS Density LUT
0019xxB5 DS Brightness
0019xxB6 DS Gamma
0089xx10 SQ Stamp Image Sequence`,DLX_EXAMS_01:`0015xx01 DS Stenos_calibr_ratio;
0015xx02 DS Stenos_magnification;
0015xx03 DS Cardiac_calibr_ratio;`,DLX_PATNT_01:"0011xx01 LT patient DOB",DLX_SERIE_01:`0019xx01 DS Angle Value 1
0019xx02 DS Angle Value 2
0019xx03 DS Angle Value 3
0019xx04 CS Angle Label 1
0019xx05 CS Angle Label 2
0019xx06 CS Angle Label 3
0019xx07 ST Adx Procedure Name
0019xx08 ST Adx Exam Name
0019xx09 SH Adx Patient Size
0019xx0A IS Adx Record View
0019xx10 DS Adx Injector Delay
0019xx11 CS Adx Auto Inject
0019xx14 IS Adx Acq Mode
0019xx15 CS Adx Camera Rotation Enable
0019xx16 CS Adx Reverse Sweep
0019xx17 IS User Spatial Filter Strength
0019xx18 IS User Zoom Factor
0019xx19 IS X Zoom
0019xx1A IS Y Zoom
0019xx1B DS Adx Focus
0019xx1C CS Adx Dose
0019xx1D IS Side Mark
0019xx1E IS Percent Landscape
0019xx1F DS Adx Exposure Duration
0019xx20 SH Ip Address
0019xx21 DS Table Vertical Position
0019xx22 DS Table Longitudinal Position
0019xx23 DS Table Lateral Position
0019xx24 DS Lambda cm Pincushion Distortion
0019xx25 DS Slope LV Regression
0019xx26 DS Intercept LV Regression
0019xx27 DS Image chain FWHM psf mm min
0019xx28 DS Image chain FWHM psf mm max`,"DR Systems, Inc.":`4453xx01 LO DR Exam ID
4453xx02 LO DR Image Type
4453xx04 LO DR File Type
4453xx05 LO DR File Suffix
4453xx0A UN DR Annotation Type
4453xx0C SQ DR Original Instance UID Sequence`,"Eclipse 60":`0029xx30 UL Private data
0029xx31 UL Private data
0029xx32 UL Private data
0029xx33 DS Private data
0029xx34 DS Private data
0029xx36 SL Private data
0029xx40 CS Private data
0029xx50 CS Private data
0029xx51 UL Private data
0029xx52 UL Private data
0029xx53 DS Private data
0029xx54 UL Private data
0029xx55 FL Private data
0029xx56 US Private data
0029xx60 LO Private data
0031xx30 UL Private data
0031xx31 UL Private data
0031xx32 LO Private data
0031xx33 UL Private data
0031xx34 UL Private data
0031xx35 UL Private data
200Dxx01 LO Private data
200Dxx02 LO Private data
200Dxx03 LO Private data
200Dxx04 LO Private data
200Dxx05 LO Private data
200Dxx06 LO Private data
200Dxx07 LO Private data
200Dxx08 LO Private data
200Dxx09 LO Private data
200Dxx0A IS Private data
200Dxx0B OB Private data
200Dxx0C IS Private data
200Dxx0D UL Private data
200Dxx0E IS Private data
200Dxx0F IS Private data
200Dxx10 IS Private data
200Dxx11 IS Private data
200Dxx12 OB Private data
200Dxx13 IS Private data
200Dxx14 IS Private data
200Dxx15 IS Private data
200Dxx1A IS Private data
200Dxx1B IS Private data
200Dxx20 SQ Private data
200Dxx27 FD Private data
200Dxx28 FD Private data
200Dxx30 LO Private data
200Dxx31 LO Private data
200Dxx32 LO Private data
200Dxx33 LO Private data
200Dxx34 LO Private data
200Dxx35 LO Private data
200Dxx36 LO Private data
200Dxx37 LO Private data
200Dxx38 LO Private data
200Dxx39 LO Private data
200Dxx3A LO Private data
200Dxx50 CS Private data
200Dxx51 CS Private data
200Dxx52 FD Private data
200Dxx53 CS Private data
200Dxx54 CS Private data
200Dxx55 FD Private data
200Dxx56 FD Private data
200Dxx57 FD Private data
200Dxx58 IS Private data
200Dxx59 FD Private data
200Dxx5A FD Private data
200Dxx5D CS Private data
200Dxx5E CS Private data
200DxxFF IS Private data
7777xx01 DA Private data
7777xx02 CS Private data
7777xx03 LO Private data
7777xx10 LO Private data
7777xx14 LT Private data`,ELGEMS_XPERT:`7FA1xx00 OB XPert Composite Report Item buffer
7FA1xx10 OB Xpert Composite Report Item Identificator`,ELSCINT1:`0003xx01 OW Offset List Structure
00E11021 DS DLP
00E11037 DS Total Saving Dose
00E1103E IS Split Is Dual Surview
00E11050 DS Acquisition Duration
00E110C4 DS Abs Bed Pos
00E1xx01 US Data Dictionary Version
00E1xx22 DS Presentation Relative Center
00E1xx23 DS Presentation Relative Part
00E1xx24 CS Presentation Horizontal Invert
00E1xx40 SH Image Label
00E1xx50 DS Acquisition Duration
00E1xx61 LO Protocol File Name
00E1xx63 SH Patient Language
00E1xx65 LO Patient Data Modification Date
01E11017 UI ECG Reference UID
01E11026 CS Phantom Type
01F11001 CS Acquisition Type
01F11002 CS Resolution
01F11004 CS Angular Sampling
01F11008 DS Scan Length
01F1100C DS Scanner Relative Center
01F1100E FL Recon Enhancement
01F11026 FD Pitch
01F11027 DS Rotation Time
01F11028 DS Table Increment
01F11032 CS View Convention
01F11033 DS Cycle Time
01F11041 LO Gating Delay
01F11045 IS Initial Heart Rate
01F11049 DS Planned mAs
01F1104B SH Collimation
01F1104C SH DOSE Right DOM
01F1104D SH Adaptive Filter
01F1104E SH Scan Type
01F1xx01 CS Acquisition Type
01F1xx03 CS Concurrent Slices Generation
01F1xx04 CS Angular Sampling Density
01F1xx05 DS Reconstruction Arc
01F1xx07 DS Table Velocity
01F1xx08 DS Acquisition Length
01F1xx0A US Edge Enhancement Weight
01F1xx0C DS Scanner Relative Center
01F1xx0D DS Rotation Angle
01F1xx26 DS Pitch
01F1xx27 DS Rotation Time
01F1xx32 CS Image View Convention
01F3xx11 SQ PS Sequence
01F7009B IS iDose Level
01F7109B IS iDose Level
01F91001 LO Mar Filter
01F91002 DS Recon Increment
01F91003 DS CTDIw
01F91004 IS Couch Direction
01F91005 IS Series No In Acquisition
01F91007 SH Dose Right ACS
01F91008 DS Left DMS Tmp Diff
01F91009 DS Right DMS Tmp Diff
01F91010 LO Dose Right Noise
01F91011 DS Zero Position
01F91012 DS Show Couch Position
01F91013 IS Recon Mode
01F91014 DS Water Size
01F91015 DS Digital Tilt
01F91016 DS Scan Arc
0601xx00 SH Implementation Version
0601xx20 DS Relative Table Position
0601xx21 DS Relative Table Height
0601xx30 SH Surview Direction
0601xx31 DS Surview Length
0601xx50 SH Image View Type
0601xx70 DS Batch Number
0601xx71 DS Batch Size
0601xx72 DS Batch Slice Number
07A1xx01 UL number of series in study
07A1xx02 UL number of images in series
07A1xx03 UL last update time
07A1xx04 UL last update date
07A1xx0A OB Tamar Compressed Pixel Data
07A1xx10 LO Tamar Software Version
07A1xx11 CS Tamar Compression Type
07A1xx14 LO protection flag
07A1xx2A CS Tamar Study Status
07A1xx36 AE Tamar Source Ae
07A1xx40 CS Tamar Study Body Part
07A1xx50 US Tamar Site Id
07A1xx85 UL Tamar Translate Flags
07A3xx01 LO Tamar Exe Software Version
07A3xx03 CS Tamar Study Has Sticky Note
07A3xx10 LO Tamar Original Curve Desc
07A3xx34 SH Tamar Study Age
6001xx10 CS Text Overlay Flag`,"FDMS 1.0":`0009xx04 SH Image Control Unit
0009xx05 OW Image UID
0009xx06 OW Route Image UID
0009xx08 UL Image Display Information Version No.
0009xx09 UL Patient Information Version No.
0009xx0C OW Film UID
0009xx10 CS Exposure Unit Type Code
0009xx80 LO Kanji Hospital Name
0009xx90 ST Distribution Code
0009xx92 SH Kanji Department Name
0009xxF0 CS Blackening Process Flag
0009xxF1 ST Processing Information Flag
0019xx15 LO Kanji Body Part for Exposure
0019xx30 LO Menu Character String
0019xx32 LO Kanji Menu Name
0019xx40 CS Image Processing Type
0019xx50 CS EDR Mode
0019xx60 SH Radiographer's Code
0019xx70 IS Split Exposure Format
0019xx71 IS No. of Split Exposure Frames
0019xx80 IS Reading Position Specification
0019xx81 IS Reading Sensitivity Center
0019xx90 SH Film Annotation Character String 1
0019xx91 SH Film Annotation Character String 2
0019xxA0 SQ Exposure Status Sequence
0019xxA1 CS Exposure Status
0019xxA2 CS Exposure Kind
0021xx10 CS FCR Image ID
0021xx30 CS Set No.
0021xx40 IS Image No. in the Set
0021xx50 CS Pair Processing Information
0021xx70 IS Film Number within the Series
0021xx80 OB Equipment Type-Specific Information
0021xx90 CS LUT Number
0023xx10 SQ Left-image Processing Parameter Sequence
0023xx20 SQ Right-image Processing Parameter Sequence
0023xx30 SQ Single-image Processing Parameter Sequence
0025xx10 US Relative Light Emission Amount Sk
0025xx11 US Term of Correction for Each IP Type St
0025xx12 US Reading Gain Gp
0025xx13 US Latitude
0025xx15 CS Image Processing Selection Flag
0025xx16 US Min
0025xx17 US Max
0025xx20 US Sensitivity Shift (S-SHFT)
0025xx21 US Contrast Shift (C-SHIFT)
0025xx30 US GT
0025xx31 SS GA
0025xx32 US GC
0025xx33 SS GS
0025xx34 SS tan \u03B8
0025xx40 US RT
0025xx41 US RN
0025xx42 US RE
0025xx43 US N
0025xx50 US DRT
0025xx51 US DRN
0025xx52 US DRE
0025xx53 US DN
0025xx60 US ORN
0025xx61 US ORE
0025xx62 US ON
0025xx63 CS ORD
0025xx70 US MDT
0025xx71 US MDB
0025xx72 US MDE
0025xx73 US MFP-DRC Suppression Characteristics Parameters
0025xx74 US MFP-DRC Frequency Characteristics Parameters
0025xx80 US MRT
0025xx81 US MRB
0025xx82 US MRE
0025xx83 US MFP-USM Suppression Characteristics Parameters
0025xx84 US MFP-USM Frequency Characteristics Parameters
0025xx90 US PTE (\u03B1 edge)
0025xx91 US PTR (\u03B1 calc)
0025xx92 US PRN
0025xx93 US PRE
0025xx94 US PEM Sstd
0025xx95 US PEM Lstd
0025xx96 CS PEM Unsharp Mask Value N
0025xxA0 US MFP GT
0025xxA1 SS MFP GA
0025xxA2 US MFP GC
0025xxA3 SS MFP GS
0027xx10 SQ \u03B3 Raw Data Table Sequence
0027xx20 SQ \u03B2 Raw Data Table Sequence
0027xx30 SQ DRC Raw Data Table Sequence
0027xx40 SQ MFP-DRC Raw Data Table Sequence
0027xx50 SQ MFP-USM Raw Data Table Sequence
0027xx60 SQ PEM \u03B1 Edge Raw Data Table Sequence
0027xx70 SQ PEM \u03B1 Calc Raw Data Table Sequence
0027xx80 SQ MFP \u03B3 Raw Data Table Sequence
0027xxA0 IS No. of Data
0027xxA1 CS Data Input Type
0027xxA2 CS Data Output Type
0029xx20 CS Image Scanning Direction
0029xx25 CS Image Rotation/Reversal Information
0029xx30 CS Extended Reading Size Value
0029xx34 US Mag./Reduc. Ratio
0029xx44 CS Line Density Code
0029xx50 CS Data Compression Code
0032xx32 PN Requesting Physician
0032xx33 LO Requesting Service
2011xx00 CS Trim Density
2011xx01 IS Trim Width
2011xx02 CS Image Mag./Reduc. Range
2011xx10 CS Image Display Format
2011xx11 CS Image Position Specifying Flag
2011xx20 OW Interpolation A-VRS System Format
50F1xx06 CS Energy Subtraction Param.
50F1xx07 CS Subtraction Registration Result
50F1xx08 CS Energy Subtraction Param. 2
50F1xx09 SL Afin Conversion Coefficient
50F1xx0A SH FNC Parameters
50F1xx10 CS Film Output Format
50F1xx20 CS Image Processing Modification Flag`,"FFP DATA":"0009xx01 UN CR Header Information","GDCM CONFORMANCE TESTS":`4D4Dxx01 SQ Array Container Sequence
4D4Dxx02 OB 0-Filled Array`,"GE ??? From Adantage Review CS":`0019xx30 LO CR EDR Mode
0019xx40 LO CR Latitude
0019xx50 LO CR Group Number
0019xx70 LO CR Image Serial Number
0019xx80 LO CR Bar Code Number
0019xx90 LO CR Film Output Exposures`,"GE LUT Asymmetry Parameter":"0045xx67 DS LUT Asymmetry","GE_GENESIS_REV3.0":`0019xx39 SS Axial Type
0019xx8F SS Swap Phase / Frequency Axis
0019xx9C SS Pulse Sequence Name
0019xx9F SS Coil Type
0019xxA4 SS SAT fat/water/none
0019xxC0 SS Bitmap of SAT Selections
0019xxC1 SS Surfacel Coil Iintensity Correction Flag
0019xxCB SS Phase Contrast Flow Axis
0019xxCC SS Phase Contrast Velocity Encoding
0019xxD5 SS Fractional Echo
0019xxD8 SS Variable Echo Flag
0019xxD9 DS Concatenated Sat
0019xxF2 SS Number of Phases
0043xx1E DS Delta Start Time
0043xx27 SH Pitch Ratio`,GEHC_CT_ADVAPP_001:`0053xx20 IS ShuttleFlag
0053xx21 IS TableSpeedNotReachesTargetFlag
0053xx40 SH IterativeReconAnnotation
0053xx41 SH IterativeReconMode
0053xx42 LO IterativeReconConfiguration
0053xx43 SH IterativeReconLevel
0053xx60 SH reconFlipRotateAnno
0053xx61 SH highResolutionFlag
0053xx62 SH RespiratoryFlag`,GEIIS:`0009xx10 SQ GE IIS Thumbnail Sequence
0029xx10 UL Shift Count
0029xx12 UL Offset
0029xx14 UL Actual Frame Number
0905xx30 LO Assigning Authority For Patient ID
0907xx10 UI Original Study Instance UID
0907xx20 UI Original Series Instance UID
0907xx30 UI Original SOP Instance UID
7FD1xx10 UL GE IIS Compression ID
7FD1xx20 UL GE IIS Multiframe Offsets`,"GEIIS PACS":`0903xx10 US Reject Image Flag
0903xx11 US Significant Flag
0903xx12 US Confidential Flag
0907xx21 US GEIIS_PREFETCH_ALGORITHM
0907xx22 US GEIIS_LIMIT_RECENT_STUDIES
0907xx23 US GEIIS_LIMIT_OLDEST_STUDIES
0907xx24 US GEIIS_LIMIT_RECENT_MONTHS
0907xx31 UI GEIIS_EXCLUDE_STUDY_UIDS`,GEMS_3DSTATE_001:`0047xxD6 ST General Description
0047xxD7 CS TDRT
0047xxD8 US NVRP
0047xxD9 US CVRPN
0047xxDA SQ Volume Rendering Presets Sequence
0047xxDB LO Preset Name
0047xxDC SS Opacity Curve X
0047xxDD FL Opacity Curve Y
0047xxDE US NOCP
0047xxDF SS Color Curve X
0047xxE1 US NCCP
0047xxE2 CS GSA
0047xxE3 CS VRSF
0047xxE4 FL AF
0047xxE5 FL DF
0047xxE6 FL SCF
0047xxE7 FL SPF
0047xxE8 FL Orthogonal Clipping Planes
0047xxE9 FL CP
0047xxEA DS CFP
0047xxEB DS CVU
0047xxEC FL RFOV
0047xxED CS PPRP
0047xxEE DS 3DWW
0047xxEF DS 3DWL
0047xxF0 CS BBV
0047xxF1 CS ERF
0047xxF2 US TDRMS
0047xxF3 FL TDSSS`,GEMS_ACQU_01:`001910xx LO Private Element Creator
0019xx02 SL Detector Channel
0019xx03 DS Cell number at Theta
0019xx04 DS Cell spacing
0019xx0F DS Horiz. Frame of ref.
0019xx11 SS Series contrast
0019xx12 SS Last pseq
0019xx13 SS Start number for baseline
0019xx14 SS End number for baseline
0019xx15 SS Start number for enhanced scans
0019xx16 SS End number for enhanced scans
0019xx17 SS Series plane
0019xx18 LO First scan ras
0019xx19 DS First scan location
0019xx1A LO Last scan ras
0019xx1B DS Last scan loc
0019xx1E DS Display field of view
0019xx23 DS Table Speed [mm/rotation]
0019xx24 DS Mid Scan Time [sec]
0019xx25 SS Mid scan flag
0019xx26 SL Tube Azimuth [degree]
0019xx27 DS Rotation Speed [msec]
0019xx2A DS x-ray On position
0019xx2B DS x-ray Off position
0019xx2C SL Number of triggers
0019xx2E DS Angle of first view
0019xx2F DS Trigger frequency
0019xx39 SS SFOV Type
0019xx40 SS Stat recon flag
0019xx41 SS Compute type
0019xx42 SS Segment Number
0019xx43 SS Total Segments Required
0019xx44 DS Interscan delay
0019xx47 SS View compression factor
0019xx4A SS Total no. of ref channels
0019xx4B SL Data size for scan data
0019xx52 SS Recon post proc. Flag
0019xx57 SS CT water number
0019xx58 SS CT bone number
0019xx5A FL Acquisition Duration
0019xx5E SL Number of channels (1...512)
0019xx5F SL Increment between channels
0019xx60 SL Starting view
0019xx61 SL Number of views
0019xx62 SL Increment between views
0019xx6A SS Dependent on #views processed
0019xx6B SS Field of view in detector cells
0019xx70 SS Value of back projection button
0019xx71 SS Set if fatq estimates were used
0019xx72 DS Z chan avg over views
0019xx73 DS Avg of left ref chans over views
0019xx74 DS Max left chan over views
0019xx75 DS Avg of right ref chans over views
0019xx76 DS Max right chan over views
0019xx7D DS Second echo
0019xx7E SS Number of echoes
0019xx7F DS Table delta
0019xx81 SS Contiguous
0019xx84 DS Peak SAR
0019xx85 SS Monitor SAR
0019xx87 DS Cardiac repetition time
0019xx88 SS Images per cardiac cycle
0019xx8A SS Actual receive gain analog
0019xx8B SS Actual receive gain digital
0019xx8D DS Delay after trigger
0019xx8F SS Swappf
0019xx90 SS Pause Interval
0019xx91 DS Pause Time
0019xx92 SL Slice offset on freq axis
0019xx93 DS Auto Prescan Center Frequency
0019xx94 SS Auto Prescan Transmit Gain
0019xx95 SS Auto Prescan Analog receiver gain
0019xx96 SS Auto Prescan Digital receiver gain
0019xx97 SL Bitmap defining CVs
0019xx98 SS Center freq. Method
0019xx9B SS Pulse Sequence Mode
0019xx9C LO Pulse Sequence Name
0019xx9D DT Pulse Sequence Date
0019xx9E LO Internal Pulse Sequence Name
0019xx9F SS Transmitting Coil Type
0019xxA0 SS Surface Coil Type
0019xxA1 SS Extremity Coil flag
0019xxA2 SL Raw data run number
0019xxA3 UL Calibrated Field strength
0019xxA4 SS SAT fat/water/bone
0019xxA5 DS Receive bandwidth
0019xxA7 DS User data 0
0019xxA8 DS User data 1
0019xxA9 DS User data 2
0019xxAA DS User data 3
0019xxAB DS User data 4
0019xxAC DS User data 5
0019xxAD DS User data 6
0019xxAE DS User data 7
0019xxAF DS User data 8
0019xxB0 DS User data 9
0019xxB1 DS User data 10
0019xxB2 DS User data 11
0019xxB3 DS User data 12
0019xxB4 DS User data 13
0019xxB5 DS User data 14
0019xxB6 DS User data 15
0019xxB7 DS User data 16
0019xxB8 DS User data 17
0019xxB9 DS User data 18
0019xxBA DS User data 19
0019xxBB DS User data 20
0019xxBC DS User data 21
0019xxBD DS User data 22
0019xxBE DS Projection angle
0019xxC0 SS Saturation planes
0019xxC1 SS Surface coil intensity
0019xxC2 SS SAT location R
0019xxC3 SS SAT location L
0019xxC4 SS SAT location A
0019xxC5 SS SAT location P
0019xxC6 SS SAT location H
0019xxC7 SS SAT location F
0019xxC8 SS SAT thickness R/L
0019xxC9 SS SAT thickness A/P
0019xxCA SS SAT thickness H/F
0019xxCB SS Phase Contrast flow axis
0019xxCC SS Velocity encoding
0019xxCD SS Thickness disclaimer
0019xxCE SS Prescan type
0019xxCF SS Prescan status
0019xxD0 SH Raw data type
0019xxD2 SS Projection Algorithm
0019xxD3 SH Projection Algorithm Name
0019xxD5 SS Fractional echo
0019xxD6 SS Prep pulse
0019xxD7 SS Cardiac phase number
0019xxD8 SS Variable echoflag
0019xxD9 DS Concatenated SAT {# DTI Diffusion Dir., release 9.0 & below}
0019xxDA SS Reference channel used
0019xxDB DS Back projector coefficient
0019xxDC SS Primary speed correction used
0019xxDD SS Overrange correction used
0019xxDE DS Dynamic Z alpha value
0019xxDF DS User data 23 {# DTI Diffusion Dir., release 9.0 & below}
0019xxE0 DS User data 24 {# DTI Diffusion Dir., release 10.0 & above}
0019xxE2 DS Velocity Encode Scale
0019xxF2 SS Fast phases
0019xxF9 DS Transmit gain`,"GEMS_ACRQA_1.0 BLOCK1":`0023xx00 LO CR Exposure Menu Code
0023xx10 LO CR Exposure Menu String
0023xx20 LO CR EDR Mode
0023xx30 LO CR Latitude
0023xx40 LO CR Group Number
0023xx50 US CR Image Serial Number
0023xx60 LO CR Bar Code Number
0023xx70 LO CR Film Output Exposure
0023xx80 LO CR Film Format
0023xx90 LO CR S-Shift String`,"GEMS_ACRQA_1.0 BLOCK2":`0023xx00 US CR S-Shift
0023xx10 DS CR C-Shift
0023xx20 DS CR GT
0023xx30 DS CR GA
0023xx40 DS CR GC
0023xx50 DS CR GS
0023xx60 DS CR RT
0023xx70 DS CR RE
0023xx80 US CR RN
0023xx90 DS CR DRT`,"GEMS_ACRQA_1.0 BLOCK3":`0023xx00 DS CR DRE
0023xx10 US CR DRN
0023xx20 DS CR ORE
0023xx30 US CR ORN
0023xx40 US CR ORD
0023xx50 LO CR Cassette Size
0023xx60 LO CR Machine ID
0023xx70 LO CR Machine Type
0023xx80 LO CR Technician Code
0023xx90 LO CR ES Parameters`,"GEMS_ACRQA_2.0 BLOCK1":`0023xx00 LO CR Exposure Menu Code
0023xx10 LO CR Exposure Menu String
0023xx20 LO CR EDR Mode
0023xx30 LO CR Latitude
0023xx40 LO CR Group Number
0023xx50 US CR Image Serial Number
0023xx60 LO CR Bar Code Number
0023xx70 LO CR Film Output Exposure
0023xx80 LO CR Film Format
0023xx90 LO CR S Shift String`,"GEMS_ACRQA_2.0 BLOCK2":`0023xx00 US CR S Shift
0023xx10 LO CR C Shift
0023xx20 LO CR GT
0023xx30 DS CR GA
0023xx40 DS CR GC
0023xx50 DS CR GS
0023xx60 LO CR RT
0023xx70 DS CR RE
0023xx80 US CR RN
0023xx90 DS CR DRT`,"GEMS_ACRQA_2.0 BLOCK3":`0023xx00 DS CR DRE
0023xx10 US CR DRN
0023xx20 DS CR ORE
0023xx30 US CR ORN
0023xx40 US CR ORD
0023xx50 LO CR Cassette Size
0023xx60 LO CR Machine ID
0023xx70 LO CR Machine Type
0023xx80 LO CR Technician Code
0023xx90 LO CR Energy Subtraction Parameters
0023xxF0 LO CR Distribution Code
0023xxFF US CR Shutters Applied`,GEMS_ADWSoft_3D1:`0047xx01 SQ Reconstruction Parameters Sequence
0047xx49 UL Volume Color
0047xx50 UL Volume Voxel Count
0047xx51 UL Volume Segment Count
0047xx53 US Volume Slice Size
0047xx54 US Volume Slice Count
0047xx55 SL Volume Threshold Value
0047xx57 DS Volume Voxel Ratio
0047xx58 DS Volume Voxel Size
0047xx59 US Volume Z Position Size
0047xx60 DS Volume Base Line
0047xx61 DS Volume Center Point
0047xx63 SL Volume Skew Base
0047xx64 DS Volume Registration Transform Rotation Matrix
0047xx65 DS Volume Registration Transform Translation Vector
0047xx66 DS Volume Tilt
0047xx70 DS KPV List
0047xx71 IS X-Ray Tube Current List
0047xx72 IS Exposure List
0047xx80 LO Acquisition DLX Identifier
0047xx81 IS Acquisition DLX 2D Series Count
0047xx85 SQ Acquisition DLX 2D Series Sequence
0047xx89 DS Contrast Agent Volume List
0047xx8A US Number Of Injections
0047xx8B US Frame Count
0047xx91 LO XA 3D Reconstruction Algorithm Name
0047xx92 CS XA 3D Reconstruction Algorithm Version
0047xx93 DA DLX Calibration Date
0047xx94 TM DLX Calibration Time
0047xx95 CS DLX Calibration Status
0047xx96 IS Used Frames
0047xx98 US Transform Count
0047xx99 SQ Transform Sequence
0047xx9A DS Transform Rotation Matrix
0047xx9B DS Transform Translation Vector
0047xx9C LO Transform Label
0047xxB0 SQ Wireframe List
0047xxB1 US Wireframe Count
0047xxB2 US Location System
0047xxB5 LO Wireframe Name
0047xxB6 LO Wireframe Group Name
0047xxB7 LO Wireframe Color
0047xxB8 SL Wireframe Attributes
0047xxB9 SL Wireframe Point Count
0047xxBA SL Wireframe Timestamp
0047xxBB SQ Wireframe Point List
0047xxBC DS Wireframe Points Coordinates
0047xxC0 DS Volume Upper Left High Corner RAS
0047xxC1 DS Volume Slice To RAS Rotation Matrix
0047xxC2 DS Volume Upper Left High Corner TLOC
0047xxD1 OB Volume Segment List
0047xxD2 OB Volume Gradient List
0047xxD3 OB Volume Density List
0047xxD4 OB Volume Z Position List
0047xxD5 OB Volume Original Index List
0047xxF4 LO Volume Name(s)
0047xxF5 DS Min original density
0047xxF6 DS Max original density
0047xxF7 DS Min Converted Density
0047xxF8 DS Max Converted Density
0047xxF9 LO Protocol Film Name
0047xxFA US Protocol Resolution
0047xxFB US Phase Number (percent)
0047xxFC OB Volume midscan times list
0047xxFD OB Volume Registered Phases List
0047xxFE LO Protocol Name
0047xxFF LO Protocol Title`,GEMS_ADWSoft_3D2:`0057xx01 OB Cardiac Reconstruction Algorithm List
0057xx02 OB Average Heart Rate for Image List
0057xx03 OB Temporal Resolution List
0057xx04 LT Layout View Preset`,GEMS_ADWSoft_DPO:`0039xx80 IS Private Entity Number
0039xx85 DA Private Entity Date
0039xx90 TM Private Entity Time
0039xx95 LO Private Entity Launch Command
0039xxAA CS Private Entity Type`,GEMS_ADWSoft_DPO1:`0039xx80 IS Private Entity Number
0039xx85 DA Private Entity Date
0039xx90 TM Private Entity Time
0039xx95 LO Private Entity Launch Command
0039xxAA CS Private Entity Type`,GEMS_AWSOFT_CD1:`0039xx65 UI Reference to Study UID
0039xx70 UI Reference to Series UID
0039xx75 IS Reference to Original Instance
0039xx80 IS DPO Number
0039xx85 DA DPO Date
0039xx90 TM DPO Time
0039xx95 LO DPO Invocation String
0039xxAA CS DPO type
0039xxFF OB DPO data`,GEMS_AWSoft_SB1:`0039xx50 UI Reference to Study UID
0039xx51 UI Reference to Series UID
0039xx52 IS Reference to Original Instance Number
0039xx95 LO Private Entity Launch Command`,GEMS_CT_CARDIAC_001:`0049xx01 SQ CT Cardiac Sequence
0049xx02 CS HeartRateAtConfirm
0049xx03 FL AvgHeartRatePriorToConfirm
0049xx04 CS MinHeartRatePriorToConfirm
0049xx05 CS MaxHeartRatePriorToConfirm
0049xx06 FL StdDevHeartRatePriorToConfirm
0049xx07 US NumHeartRateSamplesPriorToConfirm
0049xx08 CS AutoHeartRateDetectPredict
0049xx09 CS SystemOptimizedHeartRate
0049xx0A ST EkgMonitorType
0049xx0B CS NumReconSectors
0049xx0C FL RpeakTimeStamps`,GEMS_CT_HINO_01:`004Bxx01 DS Beam Thickess
004Bxx02 DS R Time
004Bxx03 IS HBC Number`,GEMS_CT_VES_01:"0051xx01 SQ CTVESSequence",GEMS_DL_FRAME_01:`0025xx02 IS Frame Id
0025xx03 DS Distance Source To Detector
0025xx04 DS Distance Source To Patient
0025xx05 DS Distance Source To Skin
0025xx06 DS Positioner Primary Angle
0025xx07 DS Positioner Secondary Angle
0025xx08 IS Beam Orientation
0025xx09 DS Larm Angle
0025xx0A SQ Frame Sequence
0025xx0B DS Target Cnr
0025xx10 DS Pivot Angle
0025xx1A DS Arc Angle
0025xx1B DS Table Vertical Position
0025xx1C DS Table Longitudinal Position
0025xx1D DS Table Lateral Position
0025xx1E IS Beam Cover Area
0025xx1F DS Kvp Actual
0025xx20 DS Mas Actual
0025xx21 DS Pw Actual
0025xx22 DS Kvp Commanded
0025xx23 DS Mas Commanded
0025xx24 DS Pw Commanded
0025xx25 CS Grid
0025xx26 DS Sensor Feedback
0025xx27 DS Target Entrance Dose
0025xx28 DS Cnr Commanded
0025xx29 DS Contrast Commanded
0025xx2A DS Ept Actual
0025xx2B IS Spectral Filter Znb
0025xx2C DS Spectral Filter Weight
0025xx2D DS Spectral Filter Density
0025xx2E IS Spectral Filter Thickness
0025xx2F IS Spectral Filter Status
0025xx30 IS Fov Dimension
0025xx33 IS Fov Origin
0025xx34 IS Collimator Left Vertical Edge
0025xx35 IS Collimator Right Vertical Edge
0025xx36 IS Collimator Up Horizontal Edge
0025xx37 IS Collimator Low Horizontal Edge
0025xx38 IS Vertices Polygonal Collimator
0025xx39 IS Contour Filter Distance
0025xx3A UL Contour Filter Angle
0025xx3B CS Table Rotation Status
0025xx3C CS Internal Label Frame`,GEMS_DL_IMG_01:`0019xx0B DS Fov Dimension Double
0019xx0C FL LV Diastolic contour
0019xx0D FL LV Systolic contour
0019xx2B FL Distance to table top
0019xx30 LO Image File Name
0019xx31 IS Default Spatial Filter Family
0019xx32 IS Default Spatial Filter Strength
0019xx33 DS Min Saturation Dose
0019xx34 DS Detector Gain
0019xx35 DS Patient Dose Limit
0019xx36 DS Preproc Image Rate Max
0019xx37 CS Sensor Roi Shape
0019xx38 DS Sensor Roi x Position
0019xx39 DS Sensor Roi y Position
0019xx3A DS Sensor Roi x Size
0019xx3B DS Sensor Roi y Size
0019xx3D DS Noise Sensitivity
0019xx3E DS Sharp Sensitivity
0019xx3F DS Contrast Sensitivity
0019xx40 DS Lag Sensitivity
0019xx41 CS Tube
0019xx42 US Detector Size Rows
0019xx43 US Detector Size Columns
0019xx44 DS Min Object Size
0019xx45 DS Max Object Size
0019xx46 DS Max Object Speed
0019xx47 CS Object Back Motion
0019xx48 UL Exposure Trajectory Family
0019xx49 DS Window Time Duration
0019xx4A CS Positioner Angle Display Mode
0019xx4B IS Detector Origin
0019xx4E DS Default Brightness Contrast
0019xx4F DS User Brightness Contrast
0019xx50 IS Source Series Number
0019xx51 IS Source Image Number
0019xx52 IS Source Frame Number
0019xx53 UI Source Series Item Id
0019xx54 UI Source Image Item Id
0019xx55 UI Source Frame Item Id
0019xx80 DS Image Dose
0019xx81 US Calibration Frame
0019xx82 CS Calibration Object
0019xx83 DS Calibration Object Size mm
0019xx84 FL Calibration Factor
0019xx85 DA Calibration Date
0019xx86 TM Calibration Time
0019xx87 US Calibration Accuracy
0019xx88 CS Calibration Extended
0019xx89 US Calibration Image Original
0019xx8A US Calibration Frame Original
0019xx8B US Calibration Number Of Points Uif
0019xx8C US Calibration Points Row
0019xx8D US Calibration Points Column
0019xx8E FL Calibration Magnification Ratio
0019xx8F LO Calibration Sw Version
0019xx90 LO Extend Calibration Sw Version
0019xx91 IS Calibration Return Code
0019xx92 DS Detector Rotation Angle
0019xx93 CS Spatial Change
0019xx94 CS Inconsistent Flag
0019xx95 CS Image Sweep
0019xx96 CS Internal Label Image
0019xx97 DS Angle 1 Increment
0019xx98 DS Angle 2 Increment
0019xx99 DS Angle 3 Increment
0019xx9A DS Sensor Feedback
0019xx9B CS Grid
0019xx9C FL Default Mask Pixel Shift
0019xx9D CS Applicable Review Mode
0019xx9E DS Log Lut Control Points
0019xx9F DS Exp Lut Control Points
0019xxA0 DS ABD Value
0019xxA1 DS Sub Window Center
0019xxA2 DS Sub Window Width
0019xxA3 DS Image Rotation
0019xxA4 CS Auto Injection Enabled
0019xxA5 CS Injection Phase
0019xxA6 DS Injection Delay
0019xxA7 IS Reference Injection Frame Number
0019xxA8 DS Injection Duration
0019xxA9 DS EPT
0019xxAA CS Can Downscan 512
0019xxAB IS Current Spatial Filter Strength
0019xxAC DS Brightness Sensitivity
0019xxAD DS Exp Lut NOSUB Control Points
0019xxAE LO SUB operator LUTs names
0019xxAF DS kVp actual vector
0019xxB0 DS mAs actual vector
0019xxB1 LO Acquisition Mode Description
0019xxB2 LO Acquisition Mode Display Label
0019xxB3 LO Acquisition Protocol User Name
0019xxB8 FL Recommended display frame rate float
0019xxB9 FL ABD Vector
0019xxBA CS Acquisition region
0019xxBB CS Acquisition SUB mode
0019xxBD CS Table rotation status vector
0019xxBE FL Source to image distance per frame vector
0019xxC2 DS pw actual vector
0019xxC4 IS Spectral filter thickness
0019xxC5 FL Preselected pivot rotation speed
0019xxC7 CS Patient position per image
0019xxC8 CS 3D structure of interest
0019xxC9 CS 3D calibration out of date flag
0019xxCA IS 3Dspin expected number of frames
0019xxD4 FL Detection gain value
0019xxD5 FL mR mAs calibration value
0019xxDC LO DRM LUT file name
0019xxDD DS DRM Strength
0019xxDE CS Acquisition Plane
0019xxDF FL LP off longitudinal position Z
0019xxE0 FL DAP of current record
0019xxE1 FL Pivot Lateral Angle
0019xxE2 FL Carm Lateral Angle
0019xxE3 FL Pivot Lateral Angle increment
0019xxE4 FL Carm Lateral Angle increment
0019xxE7 FL LP off long pos Z first frame
0019xxE8 FL LP off long pos Z increment
0019xxE9 FL Source to detector distance per frame vector`,GEMS_DL_PATNT_01:`0011xx80 UI Patient Instance Uid
0011xx81 IS Last Study Number
0011xx82 CS Patient Repaired
0011xx83 CS Lock Demographics`,GEMS_DL_SERIES:`0015xx87 IS Number of images
0019xx0B DS fov dimension double
0019xx31 IS default spatial filter family
0019xx32 IS default spatial filter strength
0019xx4B IS Detector origin
0019xx4E DS def_bright_contr
0019xx4F DS user_bright_contr
0019xx81 US Calibration frame
0019xx82 CS Calibration object
0019xx83 DS Calibration object size mm
0019xx84 FL Calibration factor
0019xx85 DA Calibration date
0019xx86 TM Calibration time
0019xx87 US Calibration accuracy
0019xx88 CS Calibration extended
0019xx89 US Calibration image original
0019xx8A US Calibration frame original
0019xx8B US Calibration nb points uif
0019xx8C US Calibration points row
0019xx8D US Calibration points column
0019xx8E FL Calibration mag ratio
0019xx8F LO Calibration sw version
0019xx90 LO Extend calib sw version
0019xx91 IS Calibration return code
0019xx92 DS detector_rot_angle
0019xx93 CS Spatial change
0019xx95 CS Image sweep
0019xx97 DS Angle 1 increment
0019xx98 DS Angle 2 increment
0019xx99 DS Angle 3 increment
0019xx9A DS sensor feedback
0019xx9D CS applicable review mode
0019xx9E DS log LUT control points
0019xx9F DS exp LUT SUB control points
0019xxA0 DS ABD value
0019xxA1 DS Sub window center
0019xxA2 DS Sub window width
0019xxA4 CS Auto injection enabled
0019xxA5 CS injection phase
0019xxA6 DS injection delay
0019xxA7 IS reference injection frame number
0019xxA9 DS EPT
0019xxAA CS can downscan 512
0019xxAB IS current spatial filter strength
0019xxAD DS exp LUT NOSUB control points
0019xxAE LO SUB operator LUTs names
0019xxC4 IS Default spatial filter family
0019xxC5 FL Preselected pivot rotation speed
0019xxC7 CS Patient position per image
0019xxC8 CS 3D structure of interest
0019xxC9 CS 3D calibration out of date flag
0019xxCA IS 3Dspin expected number of frames
0019xxD4 FL Detection gain value
0019xxD5 FL mR mAs calibration value
0019xxDC LO DRM LUT file name
0019xxDD DS DRM Strength`,GEMS_DL_SERIES_01:`0015xx85 LO Series File Name
0015xx87 IS Number Of Images
0015xx8C CS Sent Flag
0015xx8D US Item Locked
0019xx4C CS internal label
0019xx4D CS browser hide`,GEMS_DL_STUDY_01:`0015xx80 DS Study Dose
0015xx81 DS Study Total Dap
0015xx82 DS Study Fluoro Dap
0015xx83 IS Study Fluoro Time
0015xx84 DS Study Record Dap
0015xx85 IS Study Record Time
0015xx86 IS Last Xa Number
0015xx88 PN Default Operator Name
0015xx89 PN Default Performing Physician Name
0015xx8A CS Default Patient Orientation
0015xx8B IS Last Sc Number
0015xx8E UI Common Series Instance Uid
0015xx8F IS Study Number
0015xx92 FL Study dose Frontal
0015xx93 FL Study total dap Frontal
0015xx94 FL Study fluoro dap frontal
0015xx95 IS Study fluoro time frontal
0015xx96 FL Study record dap frontal
0015xx97 IS Study record time frontal
0015xx98 FL Study dose lateral
0015xx99 FL Study total dap lateral
0015xx9A FL Study fluoro dap lateral
0015xx9B IS Study fluoro time lateral
0015xx9C FL Study record dap leteral
0015xx9D IS Study record time lateral`,GEMS_DLX_DOSE_01:`0027xx01 SQ Private Radiation Dose Sequence
0027xx02 IS Run Number
0027xx03 TM Run Time
0027xx04 IS Number of Frames
0027xx05 DS Frames per Second
0027xx06 CS Plane
0027xx07 DS KV
0027xx08 DS MA
0027xx09 DS Mas
0027xx10 DS Ms
0027xx11 DS Angulation
0027xx12 DS Rotation
0027xx13 DS Focal Distance
0027xx14 DS Image Intensifier Mode`,GEMS_DRS_1:`0037xx10 LO Referring Department
0037xx20 US Screen Number
0037xx40 SH Left Orientation
0037xx42 SH Right Orientation
0037xx50 CS Inversion
0037xx60 US DSA`,GEMS_FALCON_03:`0045xx55 DS A_Coefficients
0045xx62 IS User Window Center
0045xx63 IS User Window Width
0045xx65 IS Requested Detector Entrance Dose
0045xx67 DS VOI LUT Asymmetry parameter beta
0045xx69 IS Collimator rotation
0045xx72 DS Collimator Width
0045xx73 DS Collimator Height`,GEMS_FUNCTOOL_01:`0051xx01 LO Functional Proc Group Name
0051xx02 LO Functional Processing Name
0051xx03 SL Bias of Functional Image
0051xx04 FL Scale of Functional Image
0051xx05 SL Length of Parameters String
0051xx06 LT Store Parameters string, delimited by character ESC=0x1B (27)
0051xx07 LO Functional Image Version
0051xx08 SL Store Color Ramp
0051xx09 SL Store Width of Functional Image
0051xx0A SL Store level of Functional Image
0051xx0B FL Store B-Value with Functional Image
0051xx0C LO Analysis Package`,GEMS_GDXE_ATHENAV2_INTERNAL_USE:`7FDFxx10 LT PPS Stream
7FDFxx11 LT Pixel Data References (temporary)
7FDFxx20 SS Auto Push Tag
7FDFxx25 CS PPS Status`,GEMS_GDXE_FALCON_04:`0011xx03 UI Processed Series UID
0011xx04 CS Acquisition Type
0011xx05 UI Acquisition UID
0011xx06 DS Image Dose
0011xx07 FL Study Dose
0011xx08 FL Study DAP
0011xx09 SL Non-Digital Exposures
0011xx10 SL Total Exposures
0011xx11 LT ROI
0011xx12 LT Patient Size String
0011xx13 UI SPS UID
0011xx15 DS Detector ARC Gain
0011xx16 LT Processing Debug Info
0011xx17 CS Override mode
0011xx19 DS Film Speed Selection
0011xx31 IS Detected Field of View
0011xx32 IS Adjusted Field of View
0011xx33 DS Detected Exposure Index
0011xx34 DS Compensated Detector Exposure
0011xx35 DS Uncompensated Detector Exposure
0011xx36 DS Median Anatomy Count Value
0011xx37 DS DEI lower and upper limit values
0011xx38 SL Shift Vector for Pasting
0011xx39 CS Image Number in Pasting
0011xx40 SL Pasting Overlap
0011xx41 IS Sub-image Collimator Vertices
0011xx42 LO View IP
0011xx43 IS Key-stone Coordinates
0011xx44 CS Receptor Type`,GEMS_GENIE_1:`0009xx10 LO Study Name
0009xx11 SL Study Flags
0009xx12 SL Study Type
0009xx1E UI Dataset UID
0009xx20 LO Series Object Name
0009xx21 SL Series Flags
0009xx22 SH User Orientation
0009xx23 SL Initiation Type
0009xx24 SL Initiation Delay
0009xx25 SL Initiation Count Rate
0009xx26 SL Number Energy Sets
0009xx27 SL Number Detectors
0009xx28 SL Number RR Windows
0009xx29 SL Number MG Time Slots
0009xx2A SL Number View Sets
0009xx2B LO Trigger History UID
0009xx2C LO Series Comments
0009xx2D SL Track Beat Average
0009xx2E FD Distance Prescribed
0009xx2F SL Table Direction
0009xx33 FD Rotational Continuous Speed
0009xx34 SL Gantry Motion Type (retired)
0009xx35 SL Gantry Locus Type
0009xx37 SL Starting Heart Rate
0009xx38 SL RR Window Width
0009xx39 SL RR Window Offset
0009xx3A SL Percent Cycle Imaged
0009xx40 PN Patient Object Name
0009xx41 SL Patient Flags
0009xx42 DA Patient Creation Date
0009xx43 TM Patient Creation Time
0009xx44 SL Num Views Acquired (retired)
0011xx0A SL Series Type
0011xx0B SL Effective Series Duration
0011xx0C SL Num Beats
0011xx0D LO Radio Nuclide Name
0011xx10 LO Dataset Object Name
0011xx11 IS Dataset Modified
0011xx12 LO Dataset Name
0011xx13 SL Dataset Type
0011xx14 SH Completion Time
0011xx15 SL Detector Number
0011xx16 SL Energy Number
0011xx17 SL RR Interval Window Number
0011xx18 SL MG Bin Number
0011xx19 FD Radius Of Rotation
0011xx1A SL Detector Count Zone
0011xx1B SL Num Energy Windows
0011xx1C SL Energy Offset
0011xx1D SL Energy Range
0011xx1E SL Energy Width (retired)
0011xx1F SL Image Orientation
0011xx21 DS Acq Zoom (retired)
0011xx22 DS Acq Pan (retired)
0011xx23 SL Use FOV Mask
0011xx24 SL FOV Mask Y Cutoff Distance
0011xx25 SL FOV Mask Cutoff Angle
0011xx26 SL Table Orientation
0011xx27 SL ROI Top Left
0011xx28 SL ROI Bottom Right
0011xx29 SL Uniformity Mean
0011xx2A FD Phase Duration (retired)
0011xx2C FD View X Adjustment
0011xx2D FD View Y Adjustment
0011xx2E SL Pixel Overflow Flag
0011xx2F SL Overflow Level
0011xx30 LO Picture Object Name
0011xx31 LO Acquisition Parent UID
0011xx32 LO Processing Parent UID
0011xx33 LO Energy Correct Name
0011xx34 LO Spatial Correct Name
0011xx35 LO Tuning Calib Name
0011xx36 LO Uniformity Correct Name
0011xx37 LT Acquisition Specific Correction Name
0011xx38 SL Byte Order
0011xx39 SL Compression Type
0011xx3A SL Picture Format
0011xx3B FD Pixel Scale
0011xx3C FD Pixel Offset
0011xx3D SL Energy Peak (retired)
0011xx3E SL FOV Shape
0011xx3F SL Dataset Flags
0011xx40 LO Viewing Object Name
0011xx41 SL Orientation Angle
0011xx42 FD Rotation Angle
0011xx43 SL Window Inverse Flag
0011xx44 FD Threshold Center
0011xx45 FD Threshold Width
0011xx46 SL Interpolation Type
0011xx50 LO Where Object Name
0011xx55 FD Period
0011xx56 FD Elapsed Time
0011xx57 FD FOV
0011xx61 SL Image Size
0011xx62 FD Linear FOV
0011xx63 FD Spatial Offset
0011xx64 FD Spatial Orientation
0011xx65 LO Reference Dataset UID
0011xx66 SH Starcam Reference Dataset
0011xx67 SL Reference Frame Number
0011xx68 SL Cursor Length
0011xx69 SL Number of Cursors
0011xx6A SL Cursor Coordinates
0011xx6B SL Recon Options Flag
0011xx6C FD Motion Threshold
0011xx6D UI Motion Curve UID
0011xx6E SL Recon Type
0011xx6F SL Pre Filter Type
0011xx71 SL Back Proj Filter Type
0011xx72 SL Recon Arc
0011xx73 FD Recon Pan AP Offset
0011xx74 FD Recon Pan LR Offset
0011xx75 FD Recon Area
0011xx76 SL Start View
0011xx77 SL Attenuation Type
0011xx78 SL Dual Energy Processing
0011xx79 SH Pre Filter Param
0011xx7A SH Pre Filter Param 2
0011xx7B SH Back Proj Filter Param
0011xx7C SH Back Proj Filter Param 2
0011xx7D SH Attenuation Coef
0011xx7E SL Ref Slice Width
0011xx7F FD Ref Trans Pixel Volume
0011xx81 SH Attenuation Threshold
0011xx82 FD Interpolation Distance
0011xx83 FD Interpolation Center X
0011xx84 FD Interpolation Center Y
0011xx85 SL Quant Filter Flag
0011xx86 SL Head Conversion
0011xx87 SL Slice Width Pixels
0011xx88 SL Rfmtr Trans Ref
0011xx89 FD Rfmtr Trans Ref mm
0011xx8A SL Two Line Trans Ref
0011xx8B SL Three-D Zero
0011xx8C SL Three-D Zero Length
0011xx8D SL Three-D Zero In
0013xx10 FD Digital FOV
0013xx11 SL Source Translator
0013xx12 UL RAL Flags
0013xx13 SQ Xeleris Frame Sequence
0013xx14 SL Original Image Num
0013xx15 FD Fscalar
0013xx16 SL AutoTrack Peak
0013xx17 SL AutoTrack Width
0013xx18 FD Transmission Scan Time
0013xx19 FD Transmission Mask Width
0013xx1A FD Copper Attenuator Thickness
0013xx1B FD Det Ang Separation
0013xx1C SL Axial Acceptance Angle
0013xx1D SL Theta Acceptance Value
0013xx1E FD Tomo View Offset
0013xx20 FD Accepted Beats Time
0013xx21 FD Threshold
0013xx22 FD Linear Depth
0013xx23 LO Unif Date Time
0013xx24 SL Series Accepted Beats
0013xx25 SL Series Rejected Beats
0013xx26 LT Study Comments
0015xx10 SL Frame Termination Condition
0015xx11 SL Frame Termination Value
0015xx12 SL Num ECT Phases
0015xx13 SL Num WB Scans
0015xx14 SL ECT Phase Num
0015xx15 SL WB Scan Num
0015xx16 SL Comb Head Number
0015xx17 UL Preceding Beat
0033xx07 SQ Orig SOP Instance UID
0033xx08 CS Xeleris Data Object Type
0033xx10 SL Modified
0033xx11 LO Name
0033xx16 LO ProtocolDataUID
0033xx17 SH Date
0033xx18 SH Time
0033xx19 UL ProtocoldataFlags
0033xx1A UL ProtocolName
0033xx1B LO RelevantDataUID
0033xx1C LO BulkData
0033xx1D SL IntData
0033xx1E FD DoubleData
0033xx1F OB StringData
0033xx20 LT BulkDataFormat
0033xx21 LT IntDataFormat
0033xx22 LT DoubleDataFormat
0033xx23 LT StringDataFormat
0033xx24 LT Description
0033xx30 UL Allocate trigger buffer
0033xx33 UL Number of triggers
0033xx34 UL Trigger size
0033xx35 UL Trigger data size
0033xx36 OB Trigger data
0035xx01 FD Start Angle
0055xx12 SQ Xeleris Energy Window Information Sequence
0055xx13 SQ Xeleris Energy Window Range Sequence
0055xx22 SQ Xeleris Detector Information Sequence
0055xx52 SQ Xeleris Rotation Information Sequence
0055xx62 SQ Xeleris Gated Information Sequence
0055xx63 SQ Xeleris Data Information Sequence
0055xx64 SQ SDODoubleData SQ
5001xx01 SL Modified
5001xx02 LO Name
5001xx03 SL Cid
5001xx04 SL Srid
5001xx05 LO SOPClassUID
5001xx06 LO SOPInstanceUID
5001xx07 SL CurveType
5001xx08 SL GraphType
5001xx09 LO Legend
5001xx0A LO XUnits
5001xx0B LO YUnits
5001xx0C SL Edit
5001xx0D SL Suspend
5001xx0E SL StyleLine
5001xx0F SL StyleFill
5001xx10 LO StyleColour
5001xx11 SL StyleWidth
5001xx12 SL StylePoint
5001xx13 LO StylePColour
5001xx14 SL StylePSize
5001xx15 SL Segments
5001xx16 SL SegType
5001xx17 FD SegStart
5001xx18 FD SegEnd
5001xx19 SL SegStyleLine
5001xx1A SL SegStyleFill
5001xx1B LO SegStyleColour
5001xx1C SL SegStyleWidth
5001xx1D SL SegStylePoint
5001xx1E SL SegStylePColour
5001xx1F SL SegStylePSize
5001xx20 LO SegName
5001xx21 SL SegAllowDirInt
5001xx22 SL TextAnnots
5001xx23 FD TxtX
5001xx24 FD TxtY
5001xx25 LO TxtText
5001xx26 LO TxtName
5001xx30 LO ROIName
5001xx31 LO DerivedFromImageUID
5001xx32 SL DerivedFromImages
5001xx33 UL CurveFlags
5001xx34 LO CurveName
5001xx35 LO DatasetName
5001xx36 LO CurveUID
5001xx37 FD ROIArea
5001xx38 SL Modified
5001xx39 LO Name
5001xx3A LO Software version
5001xx3B SH StartDate
5001xx3C SH CompletionDate
5001xx3D LO DetectorName
5001xx41 SL Modified
5001xx42 LO Name
5001xx43 SL Name
5001xx44 SL Name
5001xx45 LO SOPClassUID
5001xx46 LO SOPInstanceUID
5001xx47 LO NormalColor
5001xx48 LT NameFont
5001xx49 SL FillPattern
5001xx4A SL LineStyle
5001xx4B SL LineDashLength
5001xx4C SL LineThickness
5001xx4D SL Interactivity
5001xx4E SL NamePos
5001xx4F SL NameDisplay
5001xx50 LO Label
5001xx51 SL BpSeg
5001xx52 US BpSegPairs
5001xx53 SL SeedSpace
5001xx54 FD Seeds
5001xx55 SL Shape
5001xx56 FD ShapeTilt
5001xx59 SL ShapePtsSpace
5001xx5A SL ShapeCtrlPtsCounts
5001xx5B FD ShapeCtrlPts
5001xx5C SL ShapeCPSpace
5001xx5D SL ROIFlags
5001xx5E SL FrameNumber
5001xx5F SL Id
5001xx60 LO DatasetROIMapping`,GEMS_HELIOS_01:`0045xx01 SS Number of Macro Rows in Detector
0045xx02 FL Macro width at ISO Center
0045xx03 SS DAS type
0045xx04 SS DAS gain
0045xx05 SS DAS Temperature
0045xx06 CS Table Direction
0045xx07 FL Z smoothing Factor
0045xx08 SS View Weighting Mode
0045xx09 SS Sigma Row number
0045xx0A FL Minimum DAS value
0045xx0B FL Maximum Offset Value
0045xx0C SS Number of Views shifted
0045xx0D SS Z tracking Flag
0045xx0E FL Mean Z error
0045xx0F FL Z tracking Error
0045xx10 SS Start View 2A
0045xx11 SS Number of Views 2A
0045xx12 SS Start View 1A
0045xx13 SS Sigma Mode
0045xx14 SS Number of Views 1A
0045xx15 SS Start View 2B
0045xx16 SS Number Views 2B
0045xx17 SS Start View 1B
0045xx18 SS Number of Views 1B
0045xx19 SS Air Calibration Date
0045xx1A SS Air Calibration Time
0045xx1B SS Phantom Calibration Date
0045xx1C SS Phantom Calibration Time
0045xx1D SS Z Slope Calibration Date
0045xx1E SS Z Slope Calibration Time
0045xx1F SS Cross Talk Calibration Date
0045xx20 SS Cross Talk Calibration Time
0045xx21 SS Iterbone Flag
0045xx22 SS Peristaltic Flag
0045xx30 CS CardiacReconAlgorithm
0045xx31 CS AvgHeartRateForImage
0045xx32 FL Temporal Resolution
0045xx33 CS PctRpeakDelay
0045xx34 CS ActualPctRpeakDelay
0045xx36 CS EkgFullMaStartPhase
0045xx37 CS EkgFullMaEndPhase
0045xx38 CS EkgModulationMaxMa
0045xx39 CS EkgModulationMinMa
0045xx3B LO Noise Reduction Image Filter Description
0045xx3F IS RPeakTimeDelay
0045xx44 IS ActualRPeakTimeDelay
0045xx45 ST CardiacScanOptions
0045xx50 FD Temporal Center View Angle
0045xx51 FD Recon Center View Angle
0045xx52 CS WideCone Masking
0045xx53 FD WideCone Corner Blending Radius
0045xx54 FD WideCone Corner Blending Radius Offset
0045xx55 CS Internal Recon Algorithm`,GEMS_HINO_CT_01:`004Bxx01 DS Beam Thickness
004Bxx02 DS R Time
004Bxx03 IS HBC number`,GEMS_IDEN_01:`000910xx LO Private Element Creator
0009xx01 LO Full fidelity
0009xx02 SH Suite id
0009xx04 SH Product id
0009xx17 LT Series Description
0009xx27 SL Image actual date
0009xx30 SH Service id
0009xx31 SH Mobile location number
0009xxE2 LT Image Type (ORIGINAL\\PROSPECTIVE ...)
0009xxE3 UI Equipment UID
0009xxE6 SH Genesis Version - now
0009xxE7 UL Exam Record checksum
0009xxE8 SH Series Suite Id
0009xxE9 SL Actual series data time stamp`,GEMS_IMAG_01:`002710xx LO Private Element Creator
0027xx06 SL Image archive flag
0027xx10 SS Scout Type
0027xx1C SL Vma mamp
0027xx1D SS Vma phase
0027xx1E SL Vma mod
0027xx1F SL Vma clip
0027xx20 SS Smart scan ON/OFF flag
0027xx30 SH Foreign Image Revision
0027xx31 SS Imaging Mode
0027xx32 SS Pulse Sequence
0027xx33 SL Imaging Options
0027xx35 SS Plane Type
0027xx36 SL Oblique Plane
0027xx40 SH RAS letter of image location
0027xx41 FL Image location
0027xx42 FL Center R coord of plane image
0027xx43 FL Center A coord of plane image
0027xx44 FL Center S coord of plane image
0027xx45 FL Normal R coord
0027xx46 FL Normal A coord
0027xx47 FL Normal S coord
0027xx48 FL R Coord of Top Right Corner
0027xx49 FL A Coord of Top Right Corner
0027xx4A FL S Coord of Top Right Corner
0027xx4B FL R Coord of Bottom Right Corner
0027xx4C FL A Coord of Bottom Right Corner
0027xx4D FL S Coord of Bottom Right Corner
0027xx50 FL Scan Start Location
0027xx51 FL Scan End Location
0027xx52 SH RAS letter for side of image
0027xx53 SH RAS letter for anterior/posterior
0027xx54 SH RAS letter for scout start loc
0027xx55 SH RAS letter for scout end loc
0027xx60 FL Image dimension - X
0027xx61 FL Image dimension - Y
0027xx62 FL Number of Excitations
0029xx15 SL Lower range of Pixels1
0029xx16 SL Lower range of Pixels1
0029xx17 SL Lower range of Pixels2
0029xx18 SL Upper range of Pixels2
0029xx1A SL Len of tot hdr in bytes No longer supported
0029xx26 SS Version of the hdr struct
0029xx34 SL Advantage comp. Overflow
0029xx35 SL Advantage comp. Underflow`,GEMS_IMPS_01:`002910xx LO Private Element Creator
0029xx04 SL Lower range of Pixels1
0029xx05 DS Lower range of Pixels1
0029xx06 DS Lower range of Pixels1
0029xx07 SL Lower range of Pixels1
0029xx08 SH Lower range of Pixels1
0029xx09 SH Lower range of Pixels1
0029xx0A SS Lower range of Pixels1
0029xx15 SL Lower range of Pixels1
0029xx16 SL Upper range of Pixels1
0029xx17 SL Lower range of Pixels2
0029xx18 SL Upper range of Pixels2
0029xx1A SL Len of tot hdr in bytes
0029xx26 SS Version of the hdr struct
0029xx34 SL Advantage comp. Overflow
0029xx35 SL Advantage comp. Underflow
0043xx13 SS Decon kernel parameters`,GEMS_IQTB_IDEN_47:`0047xx01 SH Image Path
0047xx02 UL Image Date/Time
0047xx03 UL Queue Sequence Number
0047xx04 UL Recon Sequence ID`,GEMS_IT_US_REPORT:`0045xx11 OW Vivid excel file
0045xx12 OW Vivid CHM file
0045xx13 OW Vivid PDF file`,GEMS_LUNAR_RAW:`7003xx01 ST enCORE File Name
7003xx02 OB enCORE File Data
7003xx03 UL enCORE File Length
7003xx04 LO enCORE File Modified Time`,GEMS_MR_RAW_01:`7001xx01 OB rdb_hdr_rec
7001xx02 OB rdb_hdr_per_pass_tab
7001xx03 OB rdb_hdr_unlock_raw
7001xx04 OB rdb_hdr_data_acq_tab
7001xx05 OB rdb_hdr_nex_tab
7001xx06 OB rdb_hdr_nex_abort_tab
7001xx07 OB rdb_hdr_tool
7001xx08 OB rdb_raw_data
7001xx09 OB SSP save
7001xx0A OB UDA save
7001xx0B OB rdb_chemsat_data`,GEMS_PARM_01:`004310xx LO Private Element Creator
0043xx01 SS Bitmap of prescan options
0043xx02 SS Gradient offset in X
0043xx03 SS Gradient offset in Y
0043xx04 SS Gradient offset in Z
0043xx05 SS Img is original or unoriginal
0043xx06 SS Number of EPI shots
0043xx07 SS Views per segment
0043xx08 SS Respiratory rate, bpm
0043xx09 SS Respiratory trigger point
0043xx0A SS Type of receiver used
0043xx0B DS DB/dt Peak rate of change of gradient field
0043xx0C DS dB/dt Limits in units of percent
0043xx0D DS PSD estimated limit
0043xx0E DS PSD estimated limit in tesla per second
0043xx0F DS Saravghead
0043xx10 US Window value
0043xx11 US Total input views
0043xx12 SS X-ray chain
0043xx13 SS Decon kernel parameters
0043xx14 SS Calibration parameters
0043xx15 SS Total output views
0043xx16 SS Number of overranges
0043xx17 DS IBH image scale factors
0043xx18 DS BBH coefficients
0043xx19 SS Number of BBH chains to blend
0043xx1A SL Starting channel number
0043xx1B SS Ppscan parameters
0043xx1C SS GE image integrity
0043xx1D SS Level value
0043xx1E DS Delta Start Time [msec]
0043xx1F SL Max overranges in a view
0043xx20 DS Avg overranges all views
0043xx21 SS Corrected after glow terms
0043xx25 SS Reference channels
0043xx26 US No views ref chans blocked
0043xx27 SH Scan Pitch Ratio
0043xx28 OB Unique image iden
0043xx29 OB Histogram tables
0043xx2A OB User defined data
0043xx2B SS Private Scan Options
0043xx2C SS Effective echo spacing
0043xx2D SH Filter Mode (String slop field 1 in legacy GE MR
0043xx2E SH String slop field 2
0043xx2F SS Image Type (real, imaginary, phase, magnitude)
0043xx30 SS Vas collapse flag
0043xx31 DS Recon Center Coordinates
0043xx32 SS Vas flags
0043xx33 FL Neg_scanspacing
0043xx34 IS Offset Frequency
0043xx35 UL User_usage_tag
0043xx36 UL User_fill_map_MSW
0043xx37 UL User_fill_map_LSW
0043xx38 FL User data 25...User data 48 {User48=Effective Resolution for spiral}
0043xx39 IS Slop_int_6... slop_int_9
0043xx40 FL Trigger on position
0043xx41 FL Degree of rotation
0043xx42 SL DAS trigger source
0043xx43 SL DAS fpa gain
0043xx44 SL DAS output source
0043xx45 SL DAS ad input
0043xx46 SL DAS cal mode
0043xx47 SL DAS cal frequency
0043xx48 SL DAS reg xm
0043xx49 SL DAS auto zero
0043xx4A SS Starting channel of view
0043xx4B SL DAS xm pattern
0043xx4C SS TGGC trigger mode
0043xx4D FL Start scan to X-ray on delay
0043xx4E FL Duration of X-ray on
0043xx60 IS Slop_int_10...slop_int_17
0043xx61 UI Scanner Study Entity UID
0043xx62 SH Scanner Study ID
0043xx63 SH Raw Data ID
0043xx64 CS Image Filter
0043xx65 US Motion Correction Indicator
0043xx66 US Helical Correction Indicator
0043xx67 US IBO Correction Indicator
0043xx68 US XT Correction Indicator
0043xx69 US Q-cal Correction Indicator
0043xx6A US AV Correction Indicator
0043xx6B US L-MDK Correction Indicator
0043xx6C IS Detector Row
0043xx6D IS Area Size
0043xx6E SH Auto mA Mode
0043xx6F DS Scanner Table Entry (single gradient coil systems only)/Scanner Table Entry + Gradient Coil Selected
0043xx70 LO Paradigm Name
0043xx71 ST Paradigm Description
0043xx72 UI Paradigm UID
0043xx73 US Experiment Type
0043xx74 US #rest volumes
0043xx75 US #active volumes
0043xx76 US #dummy scans
0043xx77 SH Application Name
0043xx78 SH Application Version
0043xx79 US Slices Per Volume
0043xx7A US Expected Time Points
0043xx7B FL Regressor Values
0043xx7C FL Delay after slice group
0043xx7D US Recon mode flag word
0043xx7E LO PACC specific information
0043xx80 LO Coil ID Data
0043xx81 LO GE Coil Name
0043xx82 LO System Configuration Information
0043xx83 DS Asset R Factors
0043xx84 LO Additional Asset Data
0043xx85 UT Debug Data (text format)
0043xx86 OB Debug Data (binary format)
0043xx88 UI PURE Acquisition Calibration Series UID
0043xx89 LO Governing Body, dB/dt, and SAR definition
0043xx8A CS Private In-Plane Phase Encoding Direction
0043xx8B OB FMRI Binary Data Block
0043xx8C DS Voxel Location
0043xx8D DS SAT Band Locations
0043xx8E DS Spectro Prescan Values
0043xx8F DS Spectro Parameters
0043xx90 LO SAR Definition
0043xx91 DS SAR value
0043xx92 LO Image Error Text
0043xx93 DS Spectro Quantitation Values
0043xx94 DS Spectro Ratio Values
0043xx95 LO Prescan Reuse String
0043xx96 CS Content Qualification
0043xx97 LO Image Filtering Parameters
0043xx98 UI ASSET Acquisition Calibration Series UID
0043xx99 LO Extended Options
0043xx9A IS Rx Stack Identification
0043xx9B DS NPW factor
0043xx9C OB Research Tag 1
0043xx9D OB Research Tag 2
0043xx9E OB Research Tag 3
0043xx9F OB Research Tag 4
0043xxA0 SQ Spectroscopy Pixel Sequence
0043xxA1 SQ Spectroscopy Default Display Sequence
0043xxA2 DS MEG Data
0043xxA3 CS ASL Contrast technique
0043xxA4 LO Detailed text for ASL labeling technique
0043xxA5 IS Duration of the label or control pulse
0051xx0A SL Store level of Functional Image
0051xx0B FL Store B-Value with Functional Image
2001xx10 UI DICOM Implementation UID
2001xx11 SH DICOM Implementation Version
2001xx12 UI Within-DICOM-Implementation SOP Instance UID
2001xx13 SH Application Name
2001xx14 SH Application Version
2001xx15 SH Compatibility Version
2001xx21 UI Referenced Series UID
2001xx31 US Number of Objects Averaged
2001xx41 US Number of Expected Time Points
2001xx51 US Number of Slices Per Volume
2001xx60 US BW Image Type
2001xx61 US Experiment Type
2001xx71 UI Paradigm UID
2001xx72 LO Paradigm Name
2001xx73 ST Paradigm Description
2001xx80 OB Contrast
2001xx81 FL Regressor Values
2001xx86 US Number of Degrees of Freedom
2001xx8A FL Z Threshold
2001xx8B FL p Threshold
2001xx90 OB Processing parameters
2001xx91 OB Motion Plot
2001xx92 OB ROIs
2001xx93 OB Tracts
2001xx94 OB Report
2001xx95 OB Response Data
2001xxA0 FL Motion Parameters
2001xxA1 FL Registration Parameters
2001xxA2 FL Subject Data
2001xxB0 OB DTI Parameters
2001xxC0 OB Paradigm Info`,GEMS_PATI_01:`001110xx LO Private Element Creator
0011xx10 SS Patient Status`,GEMS_PETD_01:`0009xx01 LO GE Discovery PET Implementation Version Name
0009xx02 LO PET patient_id
0009xx03 SH PET compatible_version
0009xx04 SH GE Advance Patient.software_version
0009xx05 DT PET patient_datetime
0009xx06 SL PET type
0009xx07 UI PET exam_id
0009xx08 SH PET compatible_version
0009xx09 SH PET software_version
0009xx0A UI PET scan_id
0009xx0B SH PET compatible_version
0009xx0C SH PET software_version
0009xx0D DT PET scan_datetime
0009xx0E DT PET scan_ready
0009xx0F ST PET scan_description
0009xx10 LO PET hospital_name
0009xx11 LO PET scanner_desc
0009xx12 LO PET manufacturer
0009xx13 UI PET for_identifier
0009xx14 LO PET landmark_name
0009xx15 SH PET landmark_abbrev
0009xx16 SL PET patient_position
0009xx17 SL PET scan_perspective
0009xx18 SL PET scan_type
0009xx19 SL PET scan_mode
0009xx1A SL PET start_condition
0009xx1B SL PET start_cond_data
0009xx1C SL PET sel_stop_cond
0009xx1D SL PET sel_stop_cond_data
0009xx1E SL PET collect_deadtime
0009xx1F SL PET collect_singles
0009xx20 SL PET collect_countrate
0009xx21 SL PET countrate_period
0009xx22 SL PET delayed_events
0009xx23 SL PET delayed_bias
0009xx24 SL PET word_size
0009xx25 SL PET axial_acceptance
0009xx26 SL PET axial_angle_3d
0009xx27 SL PET theta_compression
0009xx28 SL PET axial_compression
0009xx29 FL PET gantry_tilt_angle
0009xx2A SL PET collimation
0009xx2B SL PET scan_fov
0009xx2C SL PET axial_fov
0009xx2D SL PET event_separation
0009xx2E SL PET mask_width
0009xx2F SL PET binning_mode
0009xx30 SL PET trig_rej_method
0009xx31 SL PET number_for_reject
0009xx32 SL PET lower_reject_limit
0009xx33 SL PET upper_reject_limit
0009xx34 SL PET triggers_acquired
0009xx35 SL PET triggers_rejected
0009xx36 LO PET tracer_name
0009xx37 LO PET batch_description
0009xx38 FL PET tracer_activity
0009xx39 DT PET meas_datetime
0009xx3A FL PET pre_inj_volume
0009xx3B DT PET admin_datetime
0009xx3C FL PET post_inj_activity
0009xx3D DT PET post_inj_datetime
0009xx3E SH PET radionuclide_name
0009xx3F FL PET half_life
0009xx40 FL PET positron_fraction
0009xx41 SL PET source1_holder
0009xx42 FL PET source1_activity
0009xx43 DT PET source1_meas_dt
0009xx44 SH PET source1_radnuclide
0009xx45 FL PET source1_half_life
0009xx46 SL PET source2_holder
0009xx47 FL PET source2_activity
0009xx48 DT PET source2_meas_dt
0009xx49 SH PET source2_radnuclide
0009xx4A FL PET source2_half_life
0009xx4B SL PET source_speed
0009xx4C FL PET source_location
0009xx4D SL PET emission_present
0009xx4E SL PET lower_axial_acc
0009xx4F SL PET upper_axial_acc
0009xx50 SL PET lower_coinc_limit
0009xx51 SL PET upper_coinc_limit
0009xx52 SL PET coinc_delay_offset
0009xx53 SL PET coinc_output_mode
0009xx54 SL PET upper_energy_limit
0009xx55 SL PET lower_energy_limit
0009xx56 UI PET normal_cal_id
0009xx57 UI PET normal_2d_cal_id
0009xx58 UI PET blank_cal_id
0009xx59 UI PET wc_cal_id
0009xx5A SL PET derived
0009xx5B LO PET contrast_agent
0009xx5C UI PET frame_id
0009xx5D UI PET scan_id
0009xx5E UI PET exam_id
0009xx5F LO PET patient_id
0009xx60 SH PET compatible_version
0009xx61 SH PET software_version
0009xx62 ST PET where_is_frame
0009xx63 SL PET frame_size
0009xx64 SL PET file_exists
0009xx65 SL PET patient_entry
0009xx66 FL PET table_height
0009xx67 FL PET table_z_position
0009xx68 DT PET landmark_datetime
0009xx69 SL PET slice_count
0009xx6A FL PET start_location
0009xx6B SL PET acq_delay
0009xx6C DT PET acq_start
0009xx6D SL PET acq_duration
0009xx6E SL PET acq_bin_dur
0009xx6F SL PET acq_bin_start
0009xx70 SL PET actual_stop_cond
0009xx71 FD PET total_prompts
0009xx72 FD PET total_delays
0009xx73 SL PET frame_valid
0009xx74 SL PET validity_info
0009xx75 SL PET archived
0009xx76 SL PET compression
0009xx77 SL PET uncompressed_size
0009xx78 SL PET accum_bin_dur
0009xx79 SH PET compatible_version
0009xx7A SH PET software_version
0009xx7B DT PET is_datetime
0009xx7C SL PET is_source
0009xx7D SL PET is_contents
0009xx7E SL PET is_type
0009xx7F DS PET is_reference
0009xx80 SL PET multi_patient
0009xx81 SL PET number_of_normals
0009xx82 UI PET color_map_id
0009xx83 SL PET window_level_type
0009xx84 FL PET rotate
0009xx85 SL PET flip
0009xx86 FL PET zoom
0009xx87 SL PET pan_x
0009xx88 SL PET pan_y
0009xx89 FL PET window_level_min
0009xx8A FL PET window_level_max
0009xx8B SL PET recon_method
0009xx8C SL PET attenuation
0009xx8D FL PET atten_coefficient
0009xx8E SL PET bp_filter
0009xx8F FL PET bp_filter_cutoff
0009xx90 SL PET bp_filter_order
0009xx91 FL PET bp_center_l
0009xx92 FL PET bp_center_p
0009xx93 SL PET atten_smooth
0009xx94 SL PET atten_smooth_param
0009xx95 SL PET angle_smooth_param
0009xx96 UI PET wellcountercal_id
0009xx97 UI PET trans_scan_id
0009xx98 UI PET norm_cal_id
0009xx99 UI PET blnk_cal_id
0009xx9A FL PET cac_edge_threshold
0009xx9B FL PET cac_skull_offset
0009xx9C UI PET emiss_sub_id
0009xx9D SL PET radial_filter_3d
0009xx9E FL PET radial_cutoff_3d
0009xx9F SL PET axial_filter_3d
0009xxA0 FL PET axial_cutoff_3d
0009xxA1 FL PET axial_start
0009xxA2 FL PET axial_spacing
0009xxA3 SL PET axial_angles_used
0009xxA4 SH PET compatible_version
0009xxA5 SH PET software_version
0009xxA6 SL PET slice_number
0009xxA7 FL PET total_counts
0009xxA8 OB PET other_atts
0009xxA9 SL PET other_atts_size
0009xxAA SL PET archived
0009xxAB FL PET bp_center_x
0009xxAC FL PET bp_center_y
0009xxAD UI PET trans_frame_id
0009xxAE UI PET tpluse_frame_id
0009xxB1 FL PET profile_spacing
0009xxB2 SL PET ir_num_iterations
0009xxB3 SL PET ir_num_subsets
0009xxB4 FL PET ir_recon_fov
0009xxB5 SL PET ir_corr_model
0009xxB6 SL PET ir_loop_filter
0009xxB7 FL PET ir_pre_filt_parm
0009xxB8 SL PET ir_loop_filt_parm
0009xxB9 FL PET response_filt_parm
0009xxBA SL PET post_filter
0009xxBB FL PET post_filt_parm
0009xxBC SL PET ir_regularize
0009xxBD FL PET regularize_parm
0009xxBE SL PET ac_bp_filter
0009xxBF FL PET ac_bp_filt_cut_off
0009xxC0 SL PET ac_bp_filt_order
0009xxC1 SL PET ac_img_smooth
0009xxC2 FL PET ac_img_smooth_parm
0009xxC3 SL PET scatter_method
0009xxC4 SL PET scatter_num_iter
0009xxC5 FL PET scatter_parm
0009xxC6 FL PET seg_qc_parm
0009xxC7 SL PET overlap
0009xxC8 UI PET ovlp_frm_id
0009xxC9 UI PET ovlp_trans_frm_id
0009xxCA UI PET ovlp_tpulse_frm_id
0009xxCB FL PET vqc_x_axis_trans
0009xxCC FL PET vqc_x_axis_tilt
0009xxCD FL PET vqc_y_axis_trans
0009xxCE FL PET vqc_y_axis_swivel
0009xxCF FL PET vqc_z_axis_trans
0009xxD0 FL PET vqc_z_axis_roll
0009xxD1 LO PET ctac_conv_scale
0009xxD2 UI PET image_set_id
0009xxD3 SL PET constrast_route
0009xxD4 LO PET ctac_conv_scale
0009xxD5 FL PET loop_filter_parm
0009xxD6 FL PET image_one_loc
0009xxD7 FL PET image_index_loc
0009xxD8 SL PET frame_number
0009xxD9 SL PET list_file_exists
0009xxDA ST PET where_is_list_frame
0009xxDB SL PET ir_z_filter_flag
0009xxDC FL PET ir_z_filter_ratio
0009xxDD US PET num_of_rr_interval
0009xxDE US PET num_of_time_slots
0009xxDF US PET num_of_slices
0009xxE0 US PET num_of_time_slices
0009xxE1 SL PET unlisted_scan
0009xxE2 SL PET rest_stress
0009xxE3 FL PET phase percentage
0009xxE4 ST Recon Protocol
0009xxE5 FL PET left shift
0009xxE6 FL PET posterior shift
0009xxE7 FL PET superior shift
0009xxE8 SL PET acq_bin_num
0009xxE9 FL PET acq_bin_dur_percent
0009xxEA SL 3D Filter flag
0009xxEB FL 3D Filter cutoff
0009xxEC SL 3D Filter order
0009xxF0 UI Reformat group
0011xx01 SQ GE Advance ROI Sequence
0011xx02 UI GE Advance ROI.roi_id
0011xx03 UI GE Advance ROI.image_id
0011xx04 SH GE Advance ROI.compatible_version
0011xx05 SH GE Advance ROI.software_version
0011xx06 LO GE Advance ROI.roi_name
0011xx07 DT GE Advance ROI.roi_datetime
0011xx08 SL GE Advance ROI.roi_type
0011xx09 FL GE Advance ROI.center_x
0011xx0A FL GE Advance ROI.center_y
0011xx0B FL GE Advance ROI.width
0011xx0C FL GE Advance ROI.height
0011xx0D FL GE Advance ROI.angle
0011xx0E SL GE Advance ROI.number_of_points
0011xx0F OB GE Advance ROI.roi_data
0011xx10 SL GE Advance ROI.roi_size
0011xx11 LO GE Advance ROI.color
0011xx12 SL GE Advance ROI.line_type
0011xx13 SL GE Advance ROI.line_width
0011xx14 SL GE Advance ROI.roi_number
0011xx15 SL GE Advance ROI.convex
0011xx16 SL GE Advance ROI.atten_corr_flag
0013xx01 SQ GE Advance Annotation Sequence
0013xx02 UI GE Advance Annotation.annotation_id
0013xx03 UI GE Advance Annotation.image_id
0013xx04 SH GE Advance Annotation.compatible_version
0013xx05 SH GE Advance Annotation.software_version
0013xx06 SL GE Advance Annotation.type
0013xx07 LO GE Advance Annotation.font_name
0013xx08 SH GE Advance Annotation.font_size
0013xx09 LO GE Advance Annotation.foreground_color
0013xx0A LO GE Advance Annotation.background_color
0013xx0B SL GE Advance Annotation.coordinate_system
0013xx0C FL GE Advance Annotation.start_x
0013xx0D FL GE Advance Annotation.start_y
0013xx0E FL GE Advance Annotation.end_x
0013xx0F FL GE Advance Annotation.end_y
0013xx10 SL GE Advance Annotation.start_symbol
0013xx11 SL GE Advance Annotation.end_symbol
0013xx12 OB GE Advance Annotation.annotation_data
0013xx13 SL GE Advance Annotation.annotation_size
0013xx14 LO GE Advance Annotation.label_id
0017xx01 UI PET correction_cal_id
0017xx02 SH PET compatible_version
0017xx03 SH PET software_version
0017xx04 DT PET cal_datetime
0017xx05 LO PET cal_description
0017xx06 SL PET cal_type
0017xx07 ST PET where_is_corr
0017xx08 SL PET corr_file_size
0017xx09 LO PET scan_id
0017xx0A DT PET scan_datetime
0017xx0B LO PET norm_2d_cal_id
0017xx0C SH PET hosp_identifier
0017xx0D SL PET archived
0019xx01 UI PET wc_cal_id
0019xx02 SH PET compatible_version
0019xx03 SH PET software_version
0019xx04 DT PET cal_datetime
0019xx05 SL PET cal_type
0019xx06 LO PET cal_description
0019xx07 LO PET cal_hardware
0019xx08 OB PET coefficients
0019xx09 FL PET activity_factor_hr
0019xx0A FL PET activity_factor_hs
0019xx0B FL PET activity_factor_3d
0019xx0C LO PET scan_id
0019xx0D DT PET scan_datetime
0019xx0E SH PET hosp_identifier
0019xx0F FL PET meas_activity
0019xx10 DT PET meas_datetime
0019xx11 SL PET axial_filter_3d
0019xx12 FL PET axial_cutoff_3d
0019xx13 SL PET default_flag
0019xx14 SL PET archived
0019xx15 SL PET wc_cal_rec_method
0019xx16 SL PET activity_factor_2d
0019xx17 SL PET isotope
0021xx01 US PET raw_data_type
0021xx02 UL PET raw_data_size
0023xx01 OB raw_data_blob
0023xx02 OB PET raw_data_blob
5001xx01 UI GE Advance Curve.curve_id
5001xx02 SH GE Advance Curve.compatible_version
5001xx03 SH GE Advance Curve.software_version
5001xx04 SL GE Advance Curve.statistics_type
5001xx05 LT GE Advance Curve.how_derived
5001xx06 SL GE Advance Curve.how_derived_size
5001xx07 SL GE Advance Curve.multi_patient
5001xx08 SL GE Advance Curve.deadtime
5003xx01 SQ GE Advance Graph Sequence
5003xx02 UI GE Advance Graph.graph_id
5003xx03 SH GE Advance Graph.compatible_version
5003xx04 SH GE Advance Graph.software_version
5003xx05 LO GE Advance Graph.title
5003xx06 DT GE Advance Graph.graph_datetime
5003xx07 ST GE Advance Graph.graph_description
5003xx08 LO GE Advance Graph.title_font_name
5003xx09 SH GE Advance Graph.title_font_size
5003xx0A LO GE Advance Graph.footer
5003xx0B SH GE Advance Graph.footer_font_size
5003xx0C LO GE Advance Graph.foreground_color
5003xx0D LO GE Advance Graph.background_color
5003xx0E SL GE Advance Graph.graph_border
5003xx0F SL GE Advance Graph.graph_width
5003xx10 SL GE Advance Graph.graph_height
5003xx11 SL GE Advance Graph.grid
5003xx12 LO GE Advance Graph.label_font_name
5003xx13 SH GE Advance Graph.label_font_size
5003xx14 LO GE Advance Graph.axes_color
5003xx15 LO GE Advance Graph.x_axis_label
5003xx16 SL GE Advance Graph.x_axis_units
5003xx17 FL GE Advance Graph.x_major_tics
5003xx18 FL GE Advance Graph.x_axis_min
5003xx19 FL GE Advance Graph.x_axis_max
5003xx1A LO GE Advance Graph.y_axis_label
5003xx1B SL GE Advance Graph.y_axis_units
5003xx1C FL GE Advance Graph.y_major_tics
5003xx1D FL GE Advance Graph.y_axis_min
5003xx1E FL GE Advance Graph.y_axis_max
5003xx1F LO GE Advance Graph.legend_font_name
5003xx20 SH GE Advance Graph.legend_font_size
5003xx21 SL GE Advance Graph.legend_location_x
5003xx22 SL GE Advance Graph.legend_location_y
5003xx23 SL GE Advance Graph.legend_width
5003xx24 SL GE Advance Graph.legend_height
5003xx25 SL GE Advance Graph.legend_border
5003xx26 SL GE Advance Graph.multi_patient
5005xx01 SQ GE Advance CurvePresentation Sequence
5005xx02 UI GE Advance CurvePresentation.curvepresent_id
5005xx03 UI GE Advance CurvePresentation.graph_id
5005xx04 UI GE Advance CurvePresentation.curve_id
5005xx05 SH GE Advance CurvePresentation.compatible_version
5005xx06 SH GE Advance CurvePresentation.software_version
5005xx07 LO GE Advance CurvePresentation.curve_label
5005xx08 LO GE Advance CurvePresentation.color
5005xx09 SL GE Advance CurvePresentation.line_type
5005xx0A SL GE Advance CurvePresentation.line_width
5005xx0B SL GE Advance CurvePresentation.point_symbol
5005xx0C SL GE Advance CurvePresentation.point_symbol_dim
5005xx0D LO GE Advance CurvePresentation.point_color`,GEMS_QVA_PHOTO_01:`0009xx60 FL Dodge End Diastolic Volume ml
0009xx61 FL Dodge End Systolic Volume ml
0009xx62 FL Dodge Stroke Volume ml
0009xx63 IS Dodge Ejection Fraction
0009xx64 FL Simpson End Diastolic Volume ml
0009xx65 FL Simpson End Systolic Volume ml
0009xx66 FL Simpson Stroke Volume ml
0009xx67 IS Simpson Ejection Fraction
0009xx68 FL CFX Single Hypokinesia in Region
0009xx69 FL CFX Single Hyperkinesia in Opposite Region
0009xx6A IS CFX Single Total LV contour Percent
0009xx6B FL CFX Multiple Hypokinesia in Region
0009xx6C FL CFX Multiple Hyperkinesia in Opposite Region
0009xx6D IS CFX Multiple Total LV contour Percent
0009xx6E FL RCA Single Hypokinesia in Region
0009xx6F FL RCA Single Hyperkinesia in Opposite Region
0009xx70 IS RCA Single Total LV contour Percent
0009xx71 FL RCA Multiple Hypokinesia in Region
0009xx72 FL RCA Multiple Hyperkinesia in Opposite Region
0009xx73 IS RCA Multiple Total LV contour Percent
0009xx74 FL LAD Single Hypokinesia in Region
0009xx75 FL LAD Single Hyperkinesia in Opposite Region
0009xx76 IS LAD Single Total LV contour Percent
0009xx77 FL LAD Multiple Hypokinesia in Region
0009xx78 FL LAD Multiple Hyperkinesia in Opposite Region
0009xx79 IS LAD Multiple Total LV contour Percent
0009xx7A FL Dodge End Diastolic Volume ml/m2
0009xx7C FL Dodge End Systolic Volume ml/m2
0009xx7E FL Dodge Stroke Volume ml/m2
0009xx80 FL Simpson End Diastolic Volume ml/m2
0009xx82 FL Simpson End Systolic Volume ml/m2
0009xx84 FL Simpson Stroke Volume ml/m2`,GEMS_RELA_01:`002110xx LO Private Element Creator
0021xx03 SS Series from which Prescribed
0021xx05 SH Genesis Version - now
0021xx07 UL Series Record checksum
0021xx18 SH Genesis version - Now
0021xx19 UL Acq recon record checksum
0021xx20 DS Table start location
0021xx35 SS Series from which prescribed
0021xx36 SS Image from which prescribed
0021xx37 SS Screen Format
0021xx4A LO Anatomical reference for scout
0021xx4F SS Locations in acquisition
0021xx50 SS Graphically prescribed
0021xx51 DS Rotation from source x rot
0021xx52 DS Rotation from source y rot
0021xx53 DS Rotation from source z rot
0021xx54 SH Image position
0021xx55 SH Image orientation
0021xx56 SL Num 3D slabs
0021xx57 SL Locs per 3D slab
0021xx58 SL Overlaps
0021xx59 SL Image Filtering 0.5/0.2T
0021xx5A SL Diffusion direction
0021xx5B DS Tagging Flip Angle
0021xx5C DS Tagging Orientation
0021xx5D DS Tag Spacing
0021xx5E DS RTIA_timer
0021xx5F DS Fps
0021xx81 DS Auto window/level alpha
0021xx82 DS Auto window/level beta
0021xx83 DS Auto window/level window
0021xx84 DS Auto window/level level
0021xx90 SS Tube focal spot position
0021xx91 SS Biopsy position
0021xx92 FL Biopsy T location
0021xx93 FL Biopsy ref location`,GEMS_RTEN_01:`0249xx11 DA Plan Creation Date
0249xx13 TM Plan Creation Time
0249xx14 PN Operator Name
0249xx16 LO Plan Comment
0249xx18 SQ Plan Image Sequence
0249xx1A LO Exam/Series/Image Identifier
0249xx1B IS Additional Image Identifier
0249xx1C CS Build Resolution
0249xx20 SQ Structure Sequence
0249xx22 SH Structure Name
0249xx24 CS Structure Type
0249xx28 CS Structure Color
0249xx30 SQ Slab Sequence
0249xx32 SQ Slab Image Sequence
0249xx36 DS Z Plus Thickness
0249xx38 DS Z Minus Thickness
0249xx3A DS Slab Shape
0249xx40 SQ Marker Sequence
0249xx42 SH Marker Name
0249xx44 CS Marker Color
0249xx46 DS Marker Position
0249xx50 SQ Beam Group Sequence
0249xx51 SH Group Name
0249xx52 CS Group Properties
0249xx54 SQ Beam Sequence
0249xx60 SQ Machine Reference Sequence
0249xx62 SH Machine Name
0249xx64 SH Beam Name
0249xx66 CS Particle Type
0249xx68 DS Nominal Particle Energy
0249xx70 SQ Block Sequence
0249xx72 LO Block Name
0249xx74 DS Block Shape
0249xx80 SQ Cutout Sequence
0249xx82 LO Cutout Name
0249xx84 DS Cutout Shape
0249xx90 SH Collimator Name
0249xx92 CS Collimator Type
0249xxA0 SQ Dynamic Segment Sequence
0249xxA2 DS Table Angle
0249xxA4 DS Gantry Angle
0249xxA6 DS Collimator Angle
0249xxA8 DS Isocenter Position
0249xxA9 DS Source-Surface Distance
0249xxAA DS X Symmetric Opening
0249xxAC DS Y Symmetric Opening
0249xxAE DS X Positive Jaw Position
0249xxB0 DS X Negative Jaw Position
0249xxB2 DS Y Positive Jaw Position
0249xxB4 DS Y Negative Jaw Position
0249xxB6 DS Leaf Positions
0249xxD0 CS Treatment Position`,GEMS_SENO_02:`0045xx04 CS AES
0045xx06 DS Stereo angle
0045xx09 DS Real Magnification Factor
0045xx0B CS Senograph Type
0045xx0C DS Integration Time
0045xx0D DS ROI Origin X and Y
0045xx11 DS Receptor Size cm X and Y
0045xx12 IS Receptor Size Pixels X and Y
0045xx13 ST Screen
0045xx14 DS Pixel Pitch Microns
0045xx15 IS Pixel Depth Bits
0045xx16 IS Binning Factor X and Y
0045xx1B LO Clinical View
0045xx1D DS Mean Of Raw Gray Levels
0045xx1E DS Mean Of Offset Gray Levels
0045xx1F DS Mean Of Corrected Gray Levels
0045xx20 DS Estimated Anat mean
0045xx21 DS Mean Of Log Region Gray Levels
0045xx22 DS Standard Deviation Of Raw Gray Levels
0045xx23 DS Standard Deviation Of Corrected Gray Levels
0045xx24 DS Standard Deviation Of Region Gray Levels
0045xx25 DS Standard Deviation Of Log Region Gray Levels
0045xx26 OB MAO Buffer
0045xx27 IS Set Number
0045xx28 CS WindowingType (LINEAR or GAMMA)
0045xx29 DS Windowing parameters
0045xx2A IS 2DLocX
0045xx2B IS 2DLocY
0045xx39 US Vignette Rows
0045xx3A US Vignette Columns
0045xx3B US Vignette Bits Allocated
0045xx3C US Vignette Bits Stored
0045xx3D US Vignette High Bit
0045xx3E US Vignette Pixel Representation
0045xx3F OB Vignette Pixel Data
0045xx49 DS Radiological Thickness
0045xx50 UI SC Instance UID
0045xx51 UI SC series UID
0045xx52 IS Raw Diagnostic Low
0045xx53 IS Raw Diagnostic High
0045xx54 DS Exponent
0045xx55 IS A Coefficients
0045xx56 DS Noise Reduction Sensitivity
0045xx57 DS Noise Reduction Threshold
0045xx58 DS mu
0045xx59 IS Threshold
0045xx60 IS Breast ROI X
0045xx61 IS Breast ROI Y
0045xx62 IS User Window Center
0045xx63 IS User Window Width
0045xx64 IS Segm Threshold
0045xx65 IS Detector Entrance Dose
0045xx66 IS Asymmetrical Collimation Information
0045xx71 OB STX buffer
0045xx72 DS Image Crop point`,GEMS_SERS_01:`002510xx LO Private Element Creator
0025xx06 SS Last pulse sequence used
0025xx07 SL Images in Series
0025xx10 SL Landmark Counter
0025xx11 SS Number of Acquisitions
0025xx14 SL Indicates no. of updates to header
0025xx17 SL Series Complete Flag
0025xx18 SL Number of images archived
0025xx19 SL Last image number used
0025xx1A SH Primary Receiver Suite and Host
0025xx1B OB Protocol Data Block (compressed)`,GEMS_STDY_01:`002310xx LO Private Element Creator
0023xx01 SL Number of series in Study
0023xx02 SL Number of unarchived Series
0023xx10 SS Reference image field
0023xx50 SS Summary image
0023xx70 FD Start time(secs) in first axial
0023xx74 SL No. of updates to header
0023xx7D SS Indicates study has complete info (DICOM/genesis)`,GEMS_VXTLSTATE_001:`0057xx05 SQ Volumes_info
0057xx06 SQ Image_UIDs
0057xx07 DT SUV_ScanTime
0057xx08 DT SUV_AdministredTime
0057xx09 DT SUV_MeasuredTime
0057xx10 DT SUV_PostInjectedTime
0057xx11 FL SUV_TracerActivity
0057xx12 FL SUV_PostInjectedActivity
0057xx13 FL SUV_HalfLife
0057xx14 LO SState_Version
0057xx15 SQ SegList_Seq
0057xx16 IS SegList_Count
0057xx17 OB SegList_List
0057xx18 LO SegList_Name
0057xx19 LO Volume_Filename
0057xx20 LO SegList_Label
0057xx21 SQ Bookmark_Seq
0057xx22 LT Bookmark
0057xx23 FL Cursor_position
0057xx24 UL Color_Value_Field
0057xx25 IS Count
0057xx26 SQ Views_info
0057xx27 LT View_Slot
0057xx28 IS Wireframe_Size
0057xx29 UT Wireframe
0057xx30 IS Annotation_Size
0057xx31 LT Annotation
0057xx32 IS Slider_State
0057xx33 LO Proto_Name
0057xx34 LO Proto_Title
0057xx35 LO Proto_FilmName
0057xx36 LO Proto_Step
0057xx38 LT SegList_Slots
0057xx39 IS VT_Points_Size
0057xx40 LT VT_Points
0057xx41 IS VT_Meas_Size
0057xx42 LT VT_Meas
0057xx43 IS VT_Tree_Size
0057xx44 UT VT_Tree
0057xx46 IS VT_Preset_Size
0057xx47 LT VT_Preset
0057xx48 IS VT_State_Size
0057xx49 LT VT_State
0057xx50 IS Preferences_Size
0057xx51 LT Preferences
0057xx52 IS Volume_ZComb_Filter
0057xx53 IS HTML_Page_Size
0057xx54 LT HTML_Page
0057xx55 FL Camera_Position
0057xx56 IS Slider_Size
0057xx57 LT Slider
0057xx58 LO SegList_Pretty_Name`,GEMS_XELPRV_01:`0033xx08 CS Object Type
0033xx10 SL Modified
0033xx11 LO Name
0033xx14 LO StudyId
0033xx16 LO ProtocolDataUID
0033xx17 SH Date
0033xx18 SH Time
0033xx19 UL ProtocoldataFlags
0033xx1A LO ProtocolName
0033xx1B LO StudyId
0033xx1C OB BulkData
0033xx1D SL IntData
0033xx1E FD DoubleData
0033xx1F OB StringData
0033xx20 OB BulkDataFormat
0033xx21 OB IntDataFormat
0033xx22 OB DoubleDataFormat
0033xx23 OB StringDataFormat
0033xx24 LT Description
0033xx28 LO RTName
0033xx29 LT RTSpecification
0033xx2A UL ReviewTemplatesFlags
0033xx2B LT DataValidationSpec
0033xx2C LT Description
0033xx2D LT IconDescription
0033xx50 SQ ProtocoldataSQ
0033xx51 UI PDOSOPClassUID
0033xx52 UI PDOSOPInstanceUID
0033xx60 SQ ReviewtemplateSQ
0033xx61 UI RTOSOPClassUID
0033xx62 UI RTOSOPInstanceUID
0033xx70 SQ SeriesdataSQ
0033xx71 UI SDOSOPClassUID
0033xx72 UI SDOSOPInstanceUID
0033xx73 SQ SDODoubleDataSQ
0057xx01 SQ ROISQ
0057xx02 UI SOPClassUID
0057xx03 UI SOPInstanceUID
0057xx10 IS ROINumber
0057xx11 UI Dimensions
0057xx12 UI Points
0057xx13 UI Type
0057xx14 UI Description
0057xx15 UI Data value Representation
0057xx16 UI Label
0057xx17 UI Data
0057xx41 SL Modified
0057xx42 LO Name
0057xx43 SL Rid
0057xx45 LO SOPClassUID
0057xx46 LO SOPInstanceUID
0057xx47 LO Normal Colour
0057xx48 LT NameFont
0057xx49 SL FillPattern
0057xx4A SL LineStyle
0057xx4B SL LineDashLength
0057xx4C SL LineThickness
0057xx4D SL Interactivity
0057xx4E SL NamePos
0057xx4F SL NameDisplay
0057xx50 LO Label
0057xx51 SL BpSeg
0057xx52 US BpSegpairs
0057xx53 SL SeedSpace
0057xx54 FD Seeds
0057xx55 SL Shape
0057xx56 FD ShapeTilt
0057xx59 SL ShapePtsSpace
0057xx5A SL ShapeCtrlPtsCount
0057xx5B FD Shap CtrlPts
0057xx5C SL ShapeCPSpace
0057xx5D UL ROIFlags
0057xx5E UL FrameNumber
0057xx60 LO DatasetROIMapping`,GEMS_XR3DCAL_01:`0021xx01 IS 3Dcal image rows
0021xx02 IS 3Dcal image columns
0021xx03 FL 3Dcal field of view
0021xx04 DA 3Dcal acquisition date
0021xx05 TM 3Dcal acquisition time
0021xx06 DA 3Dcal calibration processing date
0021xx07 TM 3Dcal calibration processing time
0021xx08 FL 3Dcal L arm angle
0021xx09 FL 3Dcal Pivot angle vector
0021xx0A FL 3Dcal C arm angle
0021xx0B SQ 3Dcal matrix sequence
0021xx0C LO 3Dcal matrix elements
0021xx0D LO 3Dcal algorithm version
0021xx0E FL 3Dcal 3D frame unit size
0021xx0F LO 3Dcal calibration mode
0021xx10 FL 3Dcal image frame origin row
0021xx11 FL 3Dcal image frame origin column
0021xx12 IS 3Dcal positioner pivot rotation speed
0021xx13 IS 3Dcal number of images
0021xx14 UI 3Dcal Instance UID
0021xx15 FL 3Dcal image pixel spacing
0021xx16 CS 3Dcal centering mode`,"GEMS-IT/Centricity RA600/7.0":"4113xx10 UI Number of images in study","HMC - CT - ID":`0009xx00 UN Image ID Information (e.g. Patient Name, Patient ID)
0009xx01 UN Image ID Information (e.g. Patient Comment)`,Hologic:`0011xx00 LO Hx Questionnaire
0021xx01 LT Image Analysis Data in XML
0023xx00 LO Encoding Scheme Version
0023xx01 LO P File Name
0023xx02 OB P File Data
0023xx03 UL P File Length
0023xx04 OB R File Data
0023xx05 UL R File Length`,HOLOGIC:`0011xx00 LO Hx Questionnaire
0021xx01 LT Image Analysis Data in XML
0023xx00 LO Encoding Scheme Version
0023xx01 LO P File Name
0023xx02 OB P File Data
0023xx03 UL P File Length
0023xx04 OB R File Data
0023xx05 UL R File Length`,"http://www.gemedicalsystems.com/it_solutions/bamwallthickness/1.0":`3119xx10 DT BAM WallThickness Session Date/Time
3119xx20 PN BAM WallThickness Session Creator
3119xx30 CS BAM WallThickness Session Completion Flag
3119xx40 SQ BAM WallThickness File Sequence
3119xx50 ST BAM WallThickness File Name
3119xx60 OB BAM WallThickness File Content`,"http://www.gemedicalsystems.com/it_solutions/orthoview/2.1":`3117xx10 DT OrthoView Session Date/Time
3117xx20 PN OrthoView Session Creator
3117xx30 CS OrthoView Session Completion Flag
3117xx40 SQ OrthoView File Sequence
3117xx50 ST OrthoView File Name
3117xx60 OB OrthoView File Content`,"http://www.gemedicalsystems.com/it_solutions/rad_pacs/":`3115xx01 UT Reference to pacs study
3115xx02 UT Reference to pacs image
3115xx03 CS Pacs examnotes flag`,IDEXX:`0011xx00 LO Breed Name
0011xx01 LO Species Name
0011xx02 PN Owner`,"Image (ID, Version, Size, Dump, GUID)":`8003xx00 LO ID
8003xx10 LO Version
8003xx20 UL Size
8003xx30 OB Dump
8003xx40 LO GUID`,"Imaging Dynamics Company Ltd.":`4321xx05 UN Custom Tag
4321xx10 UN Custom Tag
4321xx50 DS Custom Tag
4321xx51 DS Custom Tag
4321xx64 LO Custom Tag`,"IMS s.r.l. Biopsy Private Code":`1269xx01 IS Biopsy Image
1269xx10 IS Biopsy Markers X
1269xx11 IS Biopsy Markers Y
1269xx12 IS Biopsy Markers Number
1269xx20 IS Biopsy Area Left Border
1269xx21 IS Biopsy Area Right Border
1269xx22 IS Biopsy Area Top Border
1269xx23 IS Biopsy Area Bottom Border`,"INTEGRIS 1.0":`0009xx08 CS Exposure Channel
0009xx32 TM Exposure Start Time
0019xx00 LO APR Name
0019xx40 DS Frame Rate
0021xx12 IS Exposure Number
0029xx00 SQ Edge Enhancement Sequence
0029xx01 US Convolution Kernel Size
0029xx02 US Convolution Kernel Coefficients
0029xx03 FL Edge Enhancement Gain
0029xx08 IS Number of Exposure Results
0041xx20 DS Accumulated Fluoroscopy Dose
0041xx30 DS Accumulated Exposure Dose
0041xx40 DS Total Dose
0041xx41 US Total Number of Frames
0041xx50 SQ Exposure Information Sequence`,"INTELERAD MEDICAL SYSTEMS":`3F01xx01 LO Institution Code
3F01xx02 LO Routed Transfer AE
3F01xx03 LO Source AE
3F01xx04 LO Deferred Validation
3F01xx05 LO Series Owner`,ISI:"0009xx01 SQ SIENET General Purpose IMGF","LORAD Selenia":`0019xx06 OB Paddle ID
0019xx07 OB Paddle Position
0019xx08 OB Collimation Size`,"MAROTECH Inc.":`0037xx01 LO Some kind of version number
0037xx21 US Icon Row
0037xx22 US Icon Col
0037xx23 OB JPEG Compressed Icon`,MEDIFACE:`0029xx10 DS Window Center
0029xx11 DS Window Width`,"MeVis eatDicom":`0009xx10 UN EatDicomVersion
0009xx11 UN EatDicomOptions
0009xx21 UN TimepointsID`,"MeVis eD: Geometry Information":`0009xx11 UN GeoScannerOrigin
0009xx21 UN SlicesID`,"MeVis eD: Slice Information":"0009xx10 UN SlicesSOPInstanceUID","MeVis eD: Timepoint Information":`0009xx10 UN TPDateTime
0009xx11 UN TPDateTimeType
0009xx12 UN TPSeriesDescription
0009xx13 UN TPGradientDirections
0009xx21 UN GeometryID`,"MITRA LINKED ATTRIBUTES 1.0":"0031xx20 LO Global Patient ID","Mitra Markup 1.0":`0029xx00 OB Markup1
0029xx01 OB Markup2
0029xx02 OB Markup3
0029xx03 OB Markup4
0029xx04 OB Markup5
0029xx05 OB Markup6
0029xx06 OB Markup7
0029xx07 OB Markup8
0029xx08 OB Markup9
0029xx09 OB Markup10
0029xx10 OB Markup11
0029xx11 OB Markup12
0029xx12 OB Markup13
0029xx13 OB Markup14
0029xx14 OB Markup15`,"Mitra Object Document 1.0":`0029xx00 OB IMPAX object document
0029xx10 OB IMPAX markup XML stored`,"MITRA OBJECT UTF8 ATTRIBUTES 1.0":`0033xx02 PN Patient's Name
0033xx04 CS Study Description
0033xx06 PN Referring Physician's Name
0033xx08 PN Requesting Physician's Name
0033xx0A PN Performing Physician's Name
0033xx0C LO Reason for Study
0033xx0E LT Study Comments
0033xx13 PN Patient's Name Single Byte
0033xx14 PN Patient's Name Ideographic
0033xx15 PN Patient's Name Phonetic
0033xx16 PN Referring Physician's Name Single Byte
0033xx17 PN Referring Physician's Name Ideographic
0033xx18 PN Referring Physician's Name Phonetic
0033xx19 PN Requesting Physician's Name Single Byte
0033xx1A PN Requesting Physician's Name Ideographic
0033xx1B PN Requesting Physician's Name Phonetic
0033xx1C PN Performing Physician's Name Single Byte
0033xx1D PN Performing Physician's Name Ideographic
0033xx1E PN Performing Physician's Name Phonetic`,"Mitra Presentation 1.0":`0029xx00 CS Mitra Rotation
0029xx01 LO Mitra Window Width
0029xx02 LO Mitra Window Centre
0029xx03 IS Mitra Invert
0029xx04 IS Mitra Has Tabstop
0029xx05 CS Smooth Rotation`,"MITRA PRESENTATION 1.0":`0029xx00 CS Mitra Rotation
0029xx01 LO Mitra Window Width
0029xx02 LO Mitra Window Centre
0029xx03 IS Mitra Invert
0029xx04 IS Mitra Has Tabstop
0029xx05 CS Smooth Rotation
0029xx10 CS Breast Box x0
0029xx11 CS Breast Box y0
0029xx12 CS Breast Box x1
0029xx13 CS Breast Box y1`,MMCPrivate:`0009xx00 LO Private Creator
0009xx01 LO Technologist
0009xx02 LO ScheduledStudyDateTime
0009xx03 OB StudyAppData
0009xx04 UI ProtocolObjectID
0009xx05 LO Name
0009xx06 IS Frequency
0009xx07 SH UpdateFlag
0009xx08 SH Directory
0009xx09 LO Comments
0009xx0A LO Region
0009xx0B SH Laterality
0009xx0C TM TotalScanTime
0009xx0D LO ContrastMedium
0009xx0E LO CreateDateTime
0009xx0F LO Creator
0009xx10 LO SiteName
0009xx11 LO ReferringPhysician
0009xx12 LO Radiologist
0009xx13 LO Technologist
0009xx14 UI ProtocolUid
0009xx15 SH IsInLibrary
0009xx16 LO Gating
0009xx17 ST Note
0009xx18 IS NumberOfTasks
0009xx19 SH IsFlagRaised
0009xx1A SH IsArchived
0009xx1B SH IsDefault
0009xx1C OB ProtocolAppData
0009xx1D SH IsAllowCascadeSave
0009xx1E SH IsAllowCascadeProtect
0009xx1F SQ TaskInfo
0009xx20 UI TaskInfoObjectID
0009xx21 LO Name
0009xx22 SH TaskStatus
0009xx23 SH TaskPriority
0009xx24 SH Leaf
0009xx25 LO TaskID
0009xx26 IS Frequency
0009xx27 SH UpdateFlag
0009xx28 SH Directory
0009xx29 LO Comments
0009xx2A SH Category
0009xx2B LO Region
0009xx2C SH Laterality
0009xx2D TM ScanTime
0009xx2E LO ContrastMedium
0009xx2F LO CreateDateTime
0009xx30 LO Creator
0009xx31 LO SiteName
0009xx32 LO ReferringPhysician
0009xx33 LO Radiologist
0009xx34 LO Technologist
0009xx35 UI TaskUid
0009xx36 UI TaskInfoUid
0009xx37 SH IsInLibrary
0009xx38 IS TaskOrder
0009xx39 LO Gating
0009xx3A SH Plane
0009xx3B LO SequenceType
0009xx3C SH IsExecutive
0009xx3D ST Note
0009xx3E SH AutoStart
0009xx3F SH AutoSave
0009xx40 SH AutoArchive
0009xx41 IS QueueGroupID
0009xx42 SH IsFlagRaised
0009xx43 SH IsArchived
0009xx44 SH IsDefault
0009xx45 OB TaskInfoAppData
0009xx46 SH IsAllowCascadeSave
0009xx47 SH IsAllowCascadeProtect
0009xx48 LO ProtocolName
0009xx4E LO Cms_BodyPartExamined
0009xx4F LO IsProtected
0009xx50 OB ?StudyReservationInfo
0009xx51 LO Cmi_contrastBolusAgent
0009xx52 LO Cms_institutionName
0009xx53 LO Cms_institutionalDepartmentName
0009xx54 LO Cms_seriesDescription
0009xx55 LO Cms_operatorsName
0009xx56 LO Cms_PerformingPhysiciansName
0009xx57 ST Cms_institutionAddress
0009xx58 LO Cmi_imageComments
0009xx59 LO Cmi_instanceCreationDateTime
0009xx5A LO MppsStepStatus
0009xx5B IS FilmedCount
0009xx5C LO IsAllowCascadeSave
0009xx5D LO IsAllowCascadeProtect
0009xx5E LO IsDeleted
0009xx5F UI ProtocolObjectID
0009xx60 OB TaskInfoAppData
0009xx72 UI ProtocolTaskInfoObjectID
0009xx73 IS ProtocolTaskOrder
0009xx74 UI ProtocolTaskUid
0009xx75 OB ProtocolTaskAppData
0009xx76 SH ProtocolTaskIsAllowCascadeSave
0009xx77 SH ProtocolTaskIsAllowCascadeProtect
0011xx00 LO Private Creator
0011xx01 LO IsRapidRegistration
0011xx02 LO IsProtected
0011xx03 IS FilmedCount
0011xx04 OB ApplicationData
0011xx05 LO IsAllowCascadeSave
0011xx06 LO IsAllowCascadeProtect
0011xx07 LO IsDeleted
0019xx00 LO Private Creator
0019xx01 LO ProcType
0019xx02 LO Plane
0019xx03 SH IsSnapShotSeries
0019xx04 DS MaxFsColor
0019xx05 LO SeriesCategoryType
0019xx07 LO ImageContrastBolusAgent
0019xx08 DS ImageSliceThickness
0019xx09 DS ImageReconstructionDiameter
0019xx0A LO ImageEchoTime
0019xx0B DS ImageRepetitionTime
0019xx0C LO SequenceType
0019xx0D LO TaskUid
0019xx0E OB SeriesAppData
0019xx0F IS MultiSliceNumber
0019xx10 LO ImageScanTime
0019xx11 LO IsProtected
0019xx12 IS ImageIncrement
0019xx13 LO MppsStepStatus
0019xx14 IS StorageCommittedCount
0019xx15 IS ArchivedCount
0019xx16 IS TransferredCount
0019xx17 LO IsAllowCascadeSave
0019xx18 LO IsAllowCascadeProtect
0019xx19 LO IsDeleted
0019xx1A UI CharacterizedImageInstanceUid
0019xx1B IS CharacterizedImageCount
0019xx1C LO InternalWindowWidth
0019xx1D LO InternalWindowLevel
0019xx1E LO ?FlipAngle?
0019xx1F LO ?InversionTime?
0019xx20 UI MultiFrameSopInstanceUid
0019xx21 OB ?ScanInterface.GroupParamArchive
0029xx00 LO Private Creator
0029xx01 IS SliceNumber
0029xx02 IS PhaseNumber
0029xx03 LO ProcType
0029xx04 LO StopwatchTime
0029xx05 LO Plane
0029xx06 LO ScanTime
0029xx08 LO DualSliceFlag
0029xx09 LO SspRatio
0029xx0A LO GatingSignalSource
0029xx0B LO Rephase
0029xx0C LO HalfEcho
0029xx0D LO RectFOVRatio
0029xx0E LO HalfScan
0029xx0F LO NumShots
0029xx10 LO ContrastAgent
0029xx11 LO EchoAllocation
0029xx12 LO NumEchoShift
0029xx13 LO FatSat
0029xx14 LO MTC
0029xx15 LO NumPreSat
0029xx16 LO TargetVelocity
0029xx17 LO VENCAxis
0029xx18 LO NumVENCDirection
0029xx1C LO IsScalableWindowLevel
0029xx1D LO ThreeDSettingLineAngle
0029xx1E LO MPGTotalAxis
0029xx1F LO MPGAxisNumber
0029xx20 IS MultiEchoNumber
0029xx21 DS NaviAverageGateWidth
0029xx22 ST ShimCompensateValue
0029xx23 LO GCOffset
0029xx24 DS NaviMaxGateWidth
0029xx25 DS NaviMinGateWidth
0029xx26 DS NaviMaxGatePosition
0029xx27 DS NaviMinGatePosition
0029xx28 DS TimeDuration
0029xx29 DS TablePosition
0029xx2A DS NaviInitialGateWidth
0029xx2B DS NaviFinalGateWidth
0029xx2C DS NaviInitialGatePosition
0029xx2D DS NaviFinalGatePosition
0029xx2E DS NaviAverageGatePosition
0029xx2F OB ImageAppData
0029xx30 FD DiffusionBValue
0029xx31 SQ SharedFunctionalGroupsSequence
0029xx32 SQ PerFrameFunctionalGroupsSequence
0029xx33 DS LossyImageCompressionRatio
0029xx34 UI InstanceCreatorUID
0029xx35 UI RelatedGeneralSOPClassUID
0029xx36 UI OriginalSpecializedSOPClassUID
0029xx37 SH TimezoneOffsetFromUTC
0029xx38 CS SOPInstanceStatus
0029xx39 DT SOPAuthorizationDateandTime
0029xx3A LT SOPAuthorizationComment
0029xx3B LO AuthorizationEquipmentCertificationNumber
0029xx3C UL ConcatenationFrameOffsetNumber
0029xx3D US RepresentativeFrameNumber
0029xx3E UI ConcatenationUID
0029xx3F US InConcatenationNumber
0029xx40 CS CardiacSynchronizationTechnique
0029xx41 CS CardiacSignalSource
0029xx42 FD CardiacRRIntervalSpecified
0029xx43 CS CardiacBeatRejectionTechnique
0029xx44 IS LowRRValue
0029xx45 IS HighRRValue
0029xx46 IS IntervalsAcquired
0029xx47 IS IntervalsRejected
0029xx48 CS RespiratoryMotionCompensationTechnique
0029xx49 CS RespiratorySignalSource
0029xx4A CS BulkMotionCompensationTechnique
0029xx4B CS BulkMotionSignalSource
0029xx4C CS PixelPresentation
0029xx4D CS VolumetricProperties
0029xx4E CS VolumeBasedCalculationTechnique
0029xx4F ST AcquisitionContextDescription
0029xx50 SQ ModalityLUTSequence
0029xx51 LO LUTDescriptor
0029xx52 LO LUTExplanation
0029xx53 LO LUTData
0029xx54 CS PresentationLUTShape
0029xx55 SQ FrameAnatomySequence
0029xx56 CS FrameLaterality
0029xx57 SQ AnatomicRegionSequence
0029xx58 SH AnatomicRegionCodeValue
0029xx59 SH AnatomicRegionCodingSchemeDesignator
0029xx5A SH AnatomicRegionCodingSchemeVersion
0029xx5B LO AnatomicRegionCodeMeaning
0029xx5C SQ PixelValueTransformationSequence
0029xx5D LO RescaleType
0029xx5E SQ CardiacTriggerSequence
0029xx5F FD TriggerDelayTime
0029xx60 SQ FrameVOILUTSequence
0029xx61 LO WindowCenterAndWidthExplanation
0029xx62 CS AcquisitionContrast
0029xx63 SQ MRModifierSequence
0029xx64 CS ParallelAcquisitionTechnic
0029xx65 FD ParallelReductionFactorSecIn
0029xx66 CS InversionRecovery
0029xx67 CS FlowCompensation
0029xx68 CS FlowCompensationDirection
0029xx69 CS SpatialPreSaturation
0029xx6A CS PartialFourier
0029xx6B CS PartialFourierDirection
0029xx6C CS ResonantNucleus
0029xx6D CS KSpaceFiltering
0029xx6E CS ApplicableSafetyStandardAgency
0029xx6F LO ApplicableSafetyStandardDescription
0029xx70 SQ MRReceiveCoilSequence
0029xx71 LO ReceiveCoilManufacturerName
0029xx72 CS ReceiveCoilType
0029xx73 CS QuadratureReceiveCoil
0029xx74 LO MultiCoilConfiguration
0029xx75 CS ComplexImageComponent
0029xx76 SH PulseSequenceName
0029xx77 CS EchoPulseSequence
0029xx78 CS MultipleSpinEcho
0029xx79 CS MultiPlanarExcitation
0029xx7A CS PhaseContrast
0029xx7B CS TimeOfFlightContrast
0029xx7C CS SteadyStatePulseSequence
0029xx7D CS EchoPlanarPulseSequence
0029xx7E CS SpectrallySelectedSuppression
0029xx7F CS OversamplingPhase
0029xx80 CS SegmentedKSpaceTraversal
0029xx81 CS CoverageOfKSpace
0029xx82 SQ MRTimingAndRelatedParametersSequence
0029xx83 US RFEchoTrainLength
0029xx84 US GradientEchoTrainLength
0029xx85 CS GradientOutputType
0029xx86 FD GradientOutput
0029xx87 SQ MRFOVGeometrySequence
0029xx88 US MRAcquisitionFrequencyEncodingSteps
0029xx89 US MRAcquisitionPhaseEncodingStepsInPlane
0029xx8A US MRAcquisitionPhaseEncodingStepsOutOfPlane
0029xx8B SQ MRTransmitCoilSequence
0029xx8C SH TransmitCoilName
0029xx8D LO TransmitCoilManufacturerName
0029xx8E CS TransmitCoilType
0029xx8F SQ MREchoSequence
0029xx90 FD EffectiveEchoTime
0029xx91 SQ MRMetaboliteMapSequence
0029xx92 ST MetaboliteMapDescription
0029xx93 SQ MetaboliteMapCodeSequence
0029xx94 SH MetaboliteMapCodeValue
0029xx95 SH MetaboliteMapCodingSchemeDesignator
0029xx96 SH MetaboliteMapCodingSchemeVersion
0029xx97 LO MetaboliteMapCodeMeaning
0029xx98 SQ MRImagingModifierSequence
0029xx99 CS MagnetizationTransfer
0029xx9A CS BloodSignalNulling
0029xx9B CS Tagging
0029xx9C FD TagSpacingFirstDimension
0029xx9D FD TagSpacingSecondDimension
0029xx9E FD TagAngleFirstAxis
0029xx9F SS TagAngleSecondAxis
0029xxA0 FD TagThickness
0029xxA1 FD TaggingDelay
0029xxA2 FD TransmitterFrequency
0029xxA3 DS PixelBandwidth
0029xxA4 SQ MRVelocityEncodingSequence
0029xxA5 FD VelocityEncodingDirection
0029xxA6 FD VelocityEncodingMinimumValue
0029xxA7 FD VelocityEncodingMaximumValue
0029xxA8 SQ MRImageFrameTypeSequence
0029xxA9 CS FrameType
0029xxAA CS PixelPresentation
0029xxAB CS VolumetricProperties
0029xxAC CS VolumeBasedCalculationTechnique
0029xxAD IS FilmedCount
0029xxAE LO IsTransferred
0029xxAF LO IsArchived
0029xxB0 LO MppsStepStatus
0029xxB1 LO CommitmentStatus
0029xxB2 LO IsStorageCommitted
0029xxB3 LO IsDicom
0029xxB4 LO IsAllowCascadeSave
0029xxB5 LO IsAllowCascadeProtect
0029xxB6 LO IsDeleted
0029xxB7 OB ApplicationData
0029xxB8 LO IsAllowCascadeSave
0029xxB9 LO IsAllowCascadeProtect
0029xxBA LO IsDeleted
0029xxBB IS VOI1
0029xxBC IS VOI2
0029xxBD UI BackgroundImageInstanceUID
0029xxBE LO IsStoredToPortableMedia
0029xxBF DS Voi1
0029xxC0 FD SelectiveIRColumn
0029xxC1 DS Voi2
0029xxC2 DS MixingTime
0029xxC3 DS SelectiveIRPosition
0029xxC4 DS SelectiveIRRow
0029xxC5 DS SelectiveIRColumn
0029xxC6 DS SelectiveIROrientation
0029xxC7 LO SelectiveIRThickness
0029xxC8 SH RephaseOrderSlice
0029xxC9 SH RephaseOrderPhase
0029xxCA SH RephaseOrderFreq
0029xxCB ST MetaboliteMapDescription
0029xxCC SQ volumeLocalizationSeq
0029xxCD FD SlabThickness
0029xxCE FD SlabOrientation
0029xxCF FD MidSlabPosition
0029xxD0 LO AcqModeSliceDir
0029xxD1 LO IRThicknessRatio
0029xxD2 LO BBIRThicknessRatio
0029xxD3 LO DeltaAngle
0029xxD4 IS MultiFrameFrameNumber
0029xxD5 UI EnhancedSopInstanceUid
0029xxD6 LO PolarityOfPhaseEncoding
0029xxD7 OB PresentationStates
0029xxD9 DS Magnetic Field Direction
0041xx01 OB RawDataAppData
0041xx02 SQ RawDataIndex
0041xx03 LO ChannelNumber
0041xx04 LO AxisDirection
0041xx05 LO SlabNumbe
0041xx06 LO CardiacPhaseNumbe
0041xx07 LO EchoNumber
0041xx08 LO SliceEncodeNumber
0041xx09 LO NsaNumber
0041xx0A OB RawData
0041xx0B SS RawDataMRInfo
0041xx0C IS NumberOfVoxels
0041xx0D DS MixingTime
0041xx0E DS ADDiff
0041xx0F LO ScanTime
0041xx10 LO NumPreSat
0041xx11 LO IsStoredToPortableMedia
0041xx12 DS Voi1
0041xx13 DS Voi2
0041xx14 DS VoxelSize
0041xx15 IS FreqPoint
0041xx16 SH LowOrderShim
0041xx17 SH EccLevel
0041xx18 FL FwhmHz
0041xx19 FL FwhmPpm
0041xx1A FL WaterSupRate
0071xx01 FL ForegroundTransparency
0071xx02 LO IsDisplayBackgroundImage
0071xx03 FL ForegroundHorizontalShift
0071xx04 FL ForegroundVerticalShift
0071xx05 FL ForegroundRotationAngle
0071xx06 FL ForegroundMagnification
0071xx07 OB ApplicationData`,Mortara_Inc:`1455xx00 OW ELI Interpretation Vector
1455xx01 UN Custom ID
1455xx02 UT Race
1455xx03 UT Social Security Number
1455xx04 UT Attending Physician
1455xx05 UT Procedural Diagnosis
1455xx06 UT Note1
1455xx07 UT Note2
1455xx08 LO Order Request Number
1455xx10 LO Manufacturer Name`,NUD_PRIVATE:"7777xx02 UT Interfile","ObjectModel (ID, Version, Place, PlaceDescription)":`8101xx00 LO ID
8101xx10 LO Version`,PAPYRUS:`0009xx00 LT Original File Name
0009xx10 LT Original File Location
0009xx18 LT Data Set Identifier
0041xx00 LT Papyrus Comments
0041xx10 US Folder Type
0041xx11 LT Patient Folder Data Set ID
0041xx20 LT Folder Name
0041xx30 DA Creation Date
0041xx32 TM Creation Time
0041xx34 DA Modified Date
0041xx36 TM Modified Time
0041xx40 LT Owner Name
0041xx50 LT Folder Status
0041xx60 UL Number of Images
0041xx62 UL Number of Other
0041xxA0 LT External Folder Element DSID
0041xxA1 US External Folder Element Data Set Type
0041xxA2 LT External Folder Element File Location
0041xxA3 UL External Folder Element Length
0041xxB0 LT Internal Folder Element DSID
0041xxB1 US Internal Folder Element Data Set Type
0041xxB2 UL Internal Offset To Data Set
0041xxB3 UL Internal Offset To Image`,"PAPYRUS 3.0":`0041xx00 LT Comments
0041xx10 SQ Pointer Sequence
0041xx11 UL Image Pointer
0041xx12 UL Pixel Offset
0041xx13 SQ Image Identifier Sequence
0041xx14 SQ External PAPYRUS-File Reference Sequence
0041xx15 US Number of images
0041xx21 UI Referenced SOP Class UID
0041xx22 UI Referenced SOP Instance UID
0041xx31 LO Referenced File Name
0041xx32 LO Referenced File Path
0041xx41 UI Referenced Image SOP Class UID
0041xx42 UI Referenced Image SOP Instance UID
0041xx50 SQ Image Sequence`,"Philips EnVisor":`7777xx01 DA Date 3D/PanView internal 'dataset' file was acquired
7777xx02 CS Type of 3D or PanView
7777xx03 LO Internal 3D/PanView software version number
7777xx14 LT Private string`,"Philips EV Imaging DD 017":"2007xxC1 UI ? SOP Instance UID ?","Philips EV Imaging DD 021":"2007xx04 SL Vol Seg Edit Connectivity","Philips EV Imaging DD 022":`2007xx12 UN Volume Sequence Capture
2007xx17 UN Original SOP Instance`,"Philips Imaging DD 001":`2001xx01 FL Chemical Shift
2001xx02 IS Chemical Shift Number MR
2001xx03 FL Diffusion B-Factor
2001xx04 CS Diffusion Direction
2001xx06 CS Image Enhanced
2001xx07 CS Image Type ED ES
2001xx08 IS Phase Number
2001xx0A IS Slice Number MR
2001xx0B CS Slice Orientation
2001xx10 CS Cardiac Sync
2001xx11 FL Diffusion Echo Time
2001xx12 CS Dynamic Series
2001xx13 SL EPI Factor
2001xx14 SL Number of Echoes
2001xx15 SS Number of Locations
2001xx16 SS Number of PC Directions
2001xx17 SL Number of Phases MR
2001xx18 SL Number of Slices MR
2001xx19 CS Partial Matrix Scanned
2001xx1A FL PC Velocity
2001xx1B FL Prepulse Delay
2001xx1C CS Prepulse Type
2001xx1D IS Reconstruction Number MR
2001xx1F CS Respiration Sync
2001xx20 LO Scanning Technique Description MR
2001xx21 CS SPIR
2001xx22 FL Water Fat Shift
2001xx23 DS Flip Angle Philips
2001xx24 CS Interactive
2001xx25 SH Echo Time Display MR
2001xx26 CS Presentation State Subtraction Active
2001xx28 FL Edge Enhancement Gain Factor Sub
2001xx29 FL Edge Enhancement Gain Factor Non Sub
2001xx2A CS Edge Enhancement Taste Adapt Sub
2001xx2B CS Edge Enhancement Taste Non Sub
2001xx2C FL Harmonization Factor
2001xx2D SS Number of Stack Slices
2001xx2F FL Harmonization Gain
2001xx30 UL Log Subtraction Gain Step
2001xx31 US Mixing NR of Mask Image Numbers
2001xx32 FL Stack Radial Angle
2001xx33 CS Stack Radial Axis
2001xx34 CS Mixing Mask Operation
2001xx35 SS Stack Slice Number
2001xx36 CS Stack Type
2001xx37 CS Mixing Operation Type
2001xx3A CS Pixel Shift
2001xx3F CS Interpolation Method
2001xx42 CS Subtraction Land Marking Active
2001xx46 CS Graphic Line Style
2001xx47 FL Graphic Line Width
2001xx48 SS Graphic Annotation ID
2001xx4B CS Poly Line Interpolation Method
2001xx4C CS Poly Line Begin Point Style
2001xx4D CS Poly Line End Point Style
2001xx4E CS Window Smoothing Taste
2001xx4F FD Harmonization Offset
2001xx53 CS Window Invert
2001xx55 CS Graphic Line Color
2001xx56 CS Graphic Type (Private)
2001xx5A ST Graphic Annotation Model
2001xx5D ST Measurement Text Units
2001xx5E ST Measurement Text Type
2001xx5F SQ Stack Sequence
2001xx60 SL Number of Stacks
2001xx63 CS Examination Source
2001xx64 SH Text Type
2001xx69 SQ Display Shutter Sequence
2001xx6B SQ Has Edge Enhancement Sequence
2001xx6D LO Text Font
2001xx6E SH Series Type
2001xx6F SQ Mixing Sequence
2001xx73 SQ Referenced Mask Image Sequence
2001xx74 DS Window Center Sub
2001xx75 DS Window Width Sub
2001xx77 CS GL TrafoType
2001xx79 SQ Harmonisation Sequence
2001xx7B IS Acquisition Number
2001xx7E US Edge Enhancement Gain Taste
2001xx7F US Edge Enhancement Gain Taste Sub
2001xx80 LO Text Anchor Point Alignment
2001xx81 IS Number of Dynamic Scans
2001xx82 IS Echo Train Length
2001xx83 DS Imaging Frequency
2001xx84 DS Inversion Time
2001xx85 DS Magnetic Field Strength
2001xx87 SH Imaged Nucleus
2001xx88 DS Number of Averages
2001xx89 DS Phase FOV Percent
2001xx8A DS Sampling Percent
2001xx93 LO Text Style
2001xx94 LO Processing Order Specialization
2001xx97 SH Nucleus
2001xx9A SQ Graphic Number Sequence
2001xx9B UL Graphic Number
2001xx9D LO PIIM Subtraction Type
2001xx9F US Pixel Processing Kernel Size
2001xxA1 CS Is Raw Image
2001xxA2 US LOG Subtraction Curve Taste
2001xxA3 UL Text Color Foreground
2001xxA4 UL Text Color Background
2001xxA5 UL Text Color Shadow
2001xxC1 LO Nested Object Type Name
2001xxF1 FL Prospective Motion Correction
2001xxF2 FL Retrospective Motion Correction
2005xx14 CS Diffusion
2005xx20 SL Number of Chemical Shifts
2005xx30 FL Repetition Time
2005xx33 FL Scan Duration
2005xx35 CS Data Type
2005xx8B SH Transmitting Coil
2005xx9F CS Spectral Selective Excitation Pulse
2005xxA1 CS Syncra Scan Type`,"PHILIPS MR":"0009xx10 LO SPI Release","Philips MR Imaging DD 001":`2005xx05 CS Synergy Reconstruction Type
2005xx0F DS Window Center
2005xx10 DS Window Width
2005xx20 SL Number of Chemical Shift
2005xx30 FL Repetition Time
2005xx33 FL Acquisition Duration
2005xxA1 CS Syncra Scan Type
2005xxB0 FL Diffusion Direction RL
2005xxB1 FL Diffusion Direction AP
2005xxB2 FL Diffusion Direction FH`,"PHILIPS MR R5.5/PART":"0019xx00 DS Field of View","PHILIPS MR R5.6/PART":"0019xx00 DS Field of View","PHILIPS MR/LAST":`0019xx09 DS Main Magnetic Field
0019xx0E IS Flow Compensation
0019xxB1 IS Minimum RR Interval
0019xxB2 IS Maximum RR Interval
0019xxB3 IS Number of Rejections
0019xxB4 IS Number of RR Intervals
0019xxB5 IS Arrhythmia Rejection
0019xxC6 IS Cycled Multiple Slice
0019xxCE IS REST
0019xxD6 IS Fourier Interpolation
0019xxE0 IS Prepulse
0019xxE1 DS Prepulse Delay
0019xxF0 LT WS Protocol String 1
0019xxF1 LT WS Protocol String 2
0019xxF2 LT WS Protocol String 3
0019xxF3 LT WS Protocol String 4
0021xx21 DS Slice Gap
0021xx22 DS Stack Radial Angle
0029xx10 DS FP Min
0029xx20 DS FP Max
0029xx30 DS Scaled Minimum
0029xx40 DS Scaled Maximum
0029xx50 DS Window Minimum
0029xx60 DS Window Maximum
0029xx80 IS View Center
0029xx81 IS View Size
0029xx82 IS View Zoom
0029xx83 IS View Transform`,"PHILIPS MR/PART":`0019xx00 DS Field of View
0019xx01 IS Stack Type
0019xx05 DS CC Angulation
0019xx06 DS AP Angulation
0019xx07 DS LR Angulation
0019xx08 IS Patient Orientation 1
0019xx09 IS Patient Orientation
0019xx0A IS Slice Orientation
0019xx0B DS LR Offcenter
0019xx0C DS CC Offcenter
0019xx0D DS AP Offcenter
0019xx0F IS Number of Slices
0019xx10 DS Slice Factor
0019xx11 DS Echo Times
0019xx15 IS Dynamic Study
0019xx18 DS Heartbeat Interval
0019xx19 DS Repetition Time FFE
0019xx1A DS FFE Flip Angle
0019xx1B IS Number of Scans
0019xx22 DS Dynamic Scan Time Begin
0019xx45 IS Reconstruction Resolution
0019xx64 DS Repetition Time SE
0019xx65 DS Repetition Time IR
0019xx69 IS Number of Phases
0019xx6A IS Cardiac Frequency
0019xx6B DS Inversion Delay
0019xx6C DS Gate Delay
0019xx6D DS Gate Width
0019xx6E DS Trigger Delay Time
0019xx80 IS Number of Chemical Shifts
0019xx81 DS Chemical Shift
0019xx84 IS Number of Rows
0019xx85 IS Number of Samples
0019xx94 LO Magnetization Transfer Contrast
0019xx95 LO Spectral Presaturation With Inversion Recovery
0019xxC0 DS Trigger Delay Times
0019xxC9 IS Foldover Direction Transverse
0019xxCA IS Foldover Direction Sagittal
0019xxCB IS Foldover Direction Coronal
0019xxCF IS Number of Echoes
0019xxD0 IS Scan Resolution
0019xxD2 LO Water Fat Shift
0019xxD4 IS Artifact Reduction
0019xxD7 DS Scan Percentage
0019xxD8 IS Halfscan
0019xxD9 IS EPI Factor
0019xxDA IS Turbo Factor
0019xxE0 IS Percentage of Scan Completed
0019xxE1 DS Prepulse Delay
0019xxE3 DS Phase Contrast Velocity
0019xxFC IS Resonance Frequency
0021xx00 IS Scan Date
0021xx10 IS Image Type
0021xx20 IS Slice Number
0021xx21 IS Slice Gap
0021xx30 IS Echo Number
0021xx31 DS Patient Reference ID
0021xx35 IS Chemical Shift Number
0021xx40 IS Phase Number
0021xx50 IS Dynamic Scan Number
0021xx60 IS Number of Rows In Object
0021xx61 IS Row Number
0029xxC3 IS Scan Resolution
0029xxC4 IS Field of View
0029xxD5 LT Slice Thickness`,"PHILIPS NM -Private":`7051xx00 US Current Segment
7051xx01 US Number of Segments
7051xx02 FL Segment Start Position
7051xx03 FL Segment Stop Position
7051xx04 FL Rel. COR offset - X dir.
7051xx05 FL Rel. COR offset - Z dir.
7051xx06 US Current Rotation Number
7051xx07 US Number of Rotations
7051xx10 DS Alignment Translations
7051xx11 DS Alignment Rotations
7051xx12 DS Alignment Timestamp`,"Philips PET Private Group":`7053xx00 DS SUV Scale Factor
7053xx01 OB Private
7053xx02 OB Private
7053xx03 ST Original image file name
7053xx04 OB File Data
7053xx05 LO Worklist Info File Name
7053xx07 SQ Acquisition File Sequence
7053xx09 DS Activity Concentration Scale Factor
7053xx0F UL Segment Size
7053xx10 US Segment Number
7053xx11 US Number of Segments
7053xx12 SQ File Data Sequence`,"PHILIPS UNDOCUMENTED":`5503xx12 SL Slice Thickness
5503xx24 UT Plane
5503xx30 SS Number of Slices
5503xxA5 UT Prepulse
5503xxAE SS Contrast Agent Flag
5503xxBB SL Coil ID
5503xxC2 UT Anatomy
5503xxC3 UT Indication`,"PHILIPS UNKNOWN":`2001xx01 UN MRSeriesNrOfEchoes
2001xx02 UN MRSeriesScanningTechniqueDescription
2001xx05 UN StackSequence
2001xx06 UN Examination Source
2001xx07 UN MRSeriesAcquisitionNumber
2001xx08 UN MRSeriesNrOfDynamicScans
2005xx02 UN MRSeriesNrOfChemicalShifts
2005xx03 UN MRSeriesRepetitionTime
2005xx36 UN MRVolumeSelection`,"Philips US Imaging 60":`0031xx30 UL Private data
0031xx31 UL Private data`,"Philips US Imaging DD 033":"200Dxx0B OB Raw Data US","Philips US Imaging DD 036":`200Dxx01 LO Cols/Rows/Frames
200Dxx02 LO Cols/Rows/Frames
200Dxx03 LO Voxel Spacing`,"Philips US Private 3D":`200Dxx02 IS Threedpr Echo Vision Setting
200Dxx03 IS Threedpr Color Vision Setting
200Dxx04 IS Threedpr Transparency
200Dxx06 FD Threedpr Vision Vol Brightness
200Dxx08 IS Threedpr Low Threshold
200Dxx09 IS Threedpr Image Layout
200Dxx0A IS Threedpr Xres Filtering Enabled
200Dxx0B IS Threedpr Echo Twod Chroma Map Enabled
200Dxx0C IS Threedpr Box Outlined Enabled
200Dxx0D IS Threedpr Smoothing Enabled
200Dxx0E IS Threedpr Reference Graphic Enabled
200Dxx0F IS Threedpr Map Inverted
200Dxx10 IS Threedpr Color Stream Display Enabled
200Dxx11 IS Threedpr Echo Stream Display Enabled
200Dxx12 LO Vdb Param Color 3d Estimate Scale(2)
200Dxx13 LO Vdb Param Color 3d Estimate Apex Position (1)
200Dxx14 LO Vdb Param Color 3d Estimate Color Offset
200Dxx15 LO Vdb Param Echo 3d Estimate Dimension(2)
200Dxx16 SQ Private Native Threed Data Sequence(1)
200Dxx17 IS Threedpr Basic Vol Brightness
200Dxx18 LO Vdb Param Echo 3d Estimate Apex Position (2)
200Dxx1A IS Threedpr Echo Smoothing
200Dxx1B IS Threedpr Color Smoothing
200Dxx1E IS Threedpr Num Completed Trim Planes
200Dxx1F IS Threedpr Depth
200Dxx20 SQ Private Native Data Stream Array
200Dxx21 IS Threedpr Wall Filter
200Dxx23 FD Threedpr Baseline
200Dxx24 FD Threedpr Gain
200Dxx25 FD Threedpr Compress
200Dxx26 FD Threedpr Light Brightness
200Dxx27 FD Threedpr Elevation Scale Factor
200Dxx28 FD Threedpr Zoom Factor
200Dxx29 FD Threedpr Color Write Priority
200Dxx2A FD Threedpr Rotation Angle X
200Dxx2B FD Threedpr Rotation Angle Y
200Dxx2C FD Threedpr Data Voi Center
200Dxx2D FD Threedpr View Translation
200Dxx2E FD Threedpr Data Voi Min Point
200Dxx2F FD Threedpr Data Voi Max Point
200Dxx30 FD Threedpr Box Crop Min Point
200Dxx31 FD Threedpr Box Crop Max Point
200Dxx32 FD Threedpr Mpr Rotation Matrix
200Dxx33 FD Threedpr Vol Rotation Matrix
200Dxx34 FD Threedpr Trim Plane Equation
200Dxx35 IS Threedpr Subpage Data Version
200Dxx36 IS Threedpr Is Arbitrary Crop
200Dxx37 IS Threedpr Arbitrary Crop Dist From Center
200Dxx38 FD Threedpr Arbitrary Crop Rotation Matrix
200Dxx39 FD Threedpr Color Gain
200Dxx40 IS Threedpr Color Wall Filter Index
200Dxx41 IS Threedpr Cursor Enabled
200Dxx42 IS Threedpr Bondbox Graphic Enabled`,"Philips X-ray Imaging DD 001":`2003xx04 SQ Private enhanced Table Sequence
2003xx2F CS IsResolvePatientMixApplied`,"PHILIPS-MR-1":`0019xx11 IS Chemical Shift Number
0019xx12 IS Phase Number (Philips)
0021xx01 IS Reconstruction Number
0021xx02 IS Slice Number`,"Picker NM Private Group":`7001xx01 UI Private
7001xx02 OB Private
7001xx03 OB Private
7001xx04 OB Private
7001xx05 OB Private
7001xx06 OB Private
7001xx07 OB Private
7001xx08 OB Private
7001xx09 OB Private
7001xx10 SQ Private
7001xx11 LO Private
7001xx12 OB Private
7001xx13 US Private
7001xx14 OB Private
7001xx15 OB Private
7001xx16 OB Private
7001xx17 LO Contains a text string that includes some of the same information that appears on the Odyssey Clinical Index (image directory) for this Image.
7043xx00 SH Private.`,PMOD_1:`0055xx01 FD Frame Start Times Vector
0055xx02 FD Frame Positions Vector
0055xx03 FD Frame Orientations Vector
0055xx04 FD Frame Durations (ms) Vector
0055xx05 FD Frame Rescale Slope Vector`,PMOD_GENPET:`7FE1xx01 UT Slices Names
7FE1xx02 UT Gene Codes
7FE1xx03 UT Gene Labels`,"PMS-THORA-5.1":"0089xx20 SQ Stamp Image Sequence","PMTF INFORMATION DATA":`0029xx31 LO PMTF Information 1
0029xx32 UL PMTF Information 2
0029xx33 UL PMTF Information 3
0029xx34 CS PMTF Information 4`,"PMTF INFORMATION DATA^10":`00190071 LO ?Sequence Options?
00190073 LO ?Sequence Options?
00190088 LO ?RxGain?
001900A8 FL ?Repetition Time (/100)
001900BE SL Acquisition Duration
001900CA LO Sequence Name
001900CF SL ?acquired series (vs postproc)?
00210002 SL ?num?
00210003 SL ?num?
00210004 US ?num?
00210008 DS ?vect1?
00210009 DS ?vect2?
0021000A DS ?vect3?
00210012 DS ?vect4?`,"PMTF INFORMATION DATA^11":`00190001 OB ?character set?
0019003A FL Repetition Time (/100)
00190048 LT ?QD Whole Body?
00190049 LT ?Atlas Head?
0019004D SL ?postproc series?
0019006E SH Sequence Name
001900F1 SL Diffusion b-value x Toshiba Orientation
001900F2 FL Specific Absorption Rate Values`,"PMTF INFORMATION DATA^12":`00190005 SH ?Sequence Variant?
00190032 SH Sequence Name
00190080 FD Acquisition Duration
00190088 US Series Number Global
0019008A US Series Number Global
00190093 SL ?num?
00190094 UI Referenced SOP Instance UID
00190096 LO ?PASTA?
00190099 LO Sequence Name
0019009A DS Series Number Local
0019009C DS ?num?
001900B3 FD Acquisition Duration
001900D7 US ?vect2?
001900DE US ?num?
001900E1 FL ?vect3?
001900E2 FL ?vect3?
001900E3 TM ?time?
001900E4 US ?vect2?
001900EB US ?num?
001900EC US ?num?`,"POLYTRON-SMS 2.5":`0009xx02 UN Private Data 1
0009xx03 UN Private Data 2
0009xx04 UN Private Data 3
0009xx06 UN Private Data 3
0009xx10 UN Private Data 4
0009xx11 UN Private Data 5
0009xx12 UN Private Data 6
0089xx10 UN Private Data`,"PRIVATE ORIGINAL ATTRIBUTES":`0021xx01 SQ Private Original Attribute Sequence
0021xx05 DT Replacement Date and Time
0021xx10 LO Replacement Originator Name
0021xx12 LO Replacement Reason
0021xx70 PN Original Operators' Name`,QCA:`0009xx00 CS Analysis Type
0009xx04 LO Segment Name
0009xx12 DS Pre Catheter size
0009xx13 DS Pre Reference Diameter
0009xx14 DS Pre Minimum Lumen Diameter
0009xx15 DS Pre Average Diameter
0009xx16 DS Pre Stenosis Length
0009xx17 DS Pre Stenosis %
0009xx18 DS Pre Geometric Area Reduction %
0009xx22 DS Post Catheter Size
0009xx23 DS Post Reference Diameter
0009xx24 DS Post Minimum Lumen Diameter
0009xx25 DS Post Average Diameter
0009xx26 DS Post Stenosis Length
0009xx27 DS Post Stenosis %
0009xx28 DS Post Geometric Area Reduction %`,QCA_RESULTS:`0009xx00 CS Analysis Views
0009xx10 LO Segment
0009xx11 LO Pre Catheter Name
0009xx12 DS Pre Catheter Size
0009xx13 DS Pre Reference Diameter
0009xx14 DS Pre Minimum Lumen Diameter
0009xx15 DS Pre Average Diameter
0009xx16 DS Pre Stenosis Length
0009xx17 IS Pre Stenosis %
0009xx18 IS Pre Geometric Area Reduction %
0009xx21 LO Post Catheter Name
0009xx22 DS Post Catheter Size
0009xx23 DS Post Reference Diameter
0009xx24 DS Post Minimum Lumen Diameter
0009xx25 DS Post Average Diameter
0009xx26 DS Post Stenosis Length
0009xx27 IS Post Stenosis %
0009xx28 IS Post Geometric Area Reduction %
0009xx40 IS Calibration Frame
0009xx41 IS End Diastolic Frame
0009xx42 IS End Systolic Frame
0009xx43 DS End Diastolic Volume
0009xx44 DS End Systolic Volume
0009xx45 DS Stroke Volume
0009xx47 DS Ejection Fraction
0009xx48 DS Body Surface Area
0009xx49 SH Artery Territory Region
0009xx50 IS Number of Diseased Vessels
0009xx51 DS Hypokinesis in Region
0009xx52 DS Hyperkinesis in Opposite Region
0009xx53 IS Percent Total LV Hypokinesis
0009xx55 DS Calibration Factor`,QUASAR_INTERNAL_USE:`0009xx01 UL Rate Vector
0009xx02 UL Count Vector
0009xx03 UL Time Vector
0009xx07 US Angle Vector
0009xx08 US Camera Shape
0009xx10 US WholeBody Spots
0009xx11 US Worklist Flag
0009xx13 ST Sequence Type
0009xx14 ST Sequence Name
0009xx15 UL Avr RR Time Vector
0009xx16 UL Low Limit Vector
0009xx17 UL High Limit Vector
0009xx18 UL Begin Index Vector
0009xx19 UL End Index Vector
0009xx1A UL Raw Time Vector
0009xx1B LO Image Type String`,QVA:`0009xx40 IS Calibration Frame
0009xx41 IS End Diastolic Frame
0009xx42 IS End Systolic Frame
0009xx43 DS End Diastolic Volume
0009xx44 DS End Systolic Volume
0009xx45 DS Stroke Volume
0009xx46 DS Cardiac Output
0009xx47 DS Ejection Fraction
0009xx48 DS Body Surface Area
0009xx49 SH Artery Territory Region
0009xx50 IS Number of Diseased Vessels
0009xx51 DS Hypokinesis in Region
0009xx52 DS Hyperkinesis in Region
0009xx53 IS percent of chords with hyperkinesis <- 2 SD
0009xx54 IS percent of chords with alkinesis/dyskinesis
0009xx55 DS Calibration Factor`,RadWorksMarconi:"0029xx24 US <internal",RadWorksTBR:`3111xx02 CS AMI Compression Type (RET)
3111xxFF SQ <internal`,"SCHICK TECHNOLOGIES - Change Item Creator ID":`0021xx01 UI Change List Item UID
0021xx02 US Operation
0021xx03 DT Date
0021xx04 PN User Name
0021xx05 OB Additional Change Data`,"SCHICK TECHNOLOGIES - Change List Creator ID":`0021xx01 UI Reference Image Instance UID
0021xx02 SQ Sequence`,"SCHICK TECHNOLOGIES - Image Security Creator ID":"0029xx01 UL Image Checksum","SCHICK TECHNOLOGIES - Note Item Creator ID":`0021xx01 ST Text
0021xx02 DT Date
0021xx03 PN User Name
0021xx04 US Coordinates (X, Y)`,"SCHICK TECHNOLOGIES - Note List Creator ID":`0021xx01 UI Reference Image Instance UID
0021xx02 SQ Item`,"SCHICK TECHNOLOGIES - Viewset Creator ID":`0009xx01 UI Instance UID
0009xx02 LO Name
0009xx03 SQ Sequence
0009xx04 UL Mode
0009xx05 UL Type`,"SCHICK TECHNOLOGIES - Viewset Item Creator ID":`0009xx01 UI Image Instance UID
0009xx02 US Number
0009xx03 US Order
0009xx04 US Type
0009xx05 US Orientation
0009xx06 US Rect (Left, Top, Width, Height)
0009xx07 US Caption Height
0009xx08 US Source
0009xx09 US Default Width
0009xx0A US Default Height`,SECTRA_Ident_01:`0009xx01 LO Request number
0009xx02 LO Examination number
0009xx04 LO Series ID
0009xx05 LO Series Order
0009xx06 LO File Name
0009xx07 LO Image Data ID`,SECTRA_ImageInfo_01:`0029xx01 OB Image info
0029xx02 CS Marking
0029xx03 LO No Decompression
0029xx04 OB Image Info new`,SECTRA_OverlayInfo_01:"6001xx01 LO Sectra Overlay","SEGAMI MIML":"0031xx98 OW ?Binary XML with PHI?","SET WINDOW":`0019xx00 UN Set Window Image Filter
0019xx01 UN Set Window Magnification Power`,"SHS MagicView 300":`0029xx01 FD Zoom Factor
0029xx02 FD Pan Factor X
0029xx03 FD Pan Factor Y
0029xx04 LO NmPalette`,"SIEMENS CM VA0  ACQU":`0019xx10 LO Parameter File Name
0019xx11 LO Sequence File Name
0019xx12 LO Sequence File Owner
0019xx13 LO Sequence Description
0019xx14 LO EPI File Name
0019xx20 LO Mode File Name
0019xx30 LO Convolution Kernel Comment 1
0019xx31 LO Convolution Kernel Comment 2
0019xx32 LO Convolution Kernel Comment 3
0019xx33 LO Convolution Kernel Comment 4
0019xx34 LO Convolution Kernel Comment 5
0019xx35 LO Convolution Kernel Comment 6
0019xx36 LO Convolution Kernel Comment 7
0019xx37 LO Convolution Kernel Comment 8
0019xx38 LO Convolution Kernel Comment 9
0019xx39 LO Convolution Kernel Comment 10
0019xx3A LO Reading Code RZ1 Comment 1
0019xx3B LO Reading Code RZ1 Comment 2
0019xx3C LO Reading Code RZ2 Comment 1`,"SIEMENS CM VA0  CMS":`0009xx00 IS Number of Measurements
0009xx10 CS Storage Mode
0009xx12 UL Evaluation Mask Image
0009xx26 DA Table Zero Date
0009xx27 TM Table Zero Time
0011xx10 DA Registration Date
0011xx11 TM Registration Time
0011xx23 DS Used Patient Weight
0011xx40 IS Organ Code
0013xx00 PN Modifying Physician
0013xx10 DA Modification Date
0013xx12 TM Modification Time
0013xx20 PN Patient Name
0013xx22 LO Patient Id
0013xx30 DA Patient Birthdate
0013xx31 DS Patient Weight
0013xx32 PN Patient Maiden Name
0013xx33 PN Referring Physician
0013xx34 LO Admitting Diagnosis
0013xx35 CS Patient Sex
0013xx40 LO Procedure Description
0013xx42 CS Rest Direction
0013xx44 CS Patient Position
0013xx46 SH View Direction
0019xx10 IS Net Frequency
0019xx20 CS Measurement Mode
0019xx30 CS Calculation Mode
0019xx50 IS Noise Level
0019xx60 IS Number of Data Bytes
0021xx20 DS Field of View
0021xx22 DS Image Magnification Factor
0021xx24 DS Image Scroll Offset
0021xx26 IS Image Pixel Offset
0021xx30 CS View Direction
0021xx32 CS Rest Direction
0021xx60 DS Image Position
0021xx61 DS Image Normal
0021xx63 DS Image Distance
0021xx65 US Image Positioning History Mask
0021xx6A DS Image Row
0021xx6B DS Image Column
0021xx70 CS Patient Orientation Set 1
0021xx71 CS Patient Orientation Set 2
0021xx80 LO Study Name
0021xx82 SH Study Type
0029xx10 CS Window Style
0029xx11 CS Window Look
0029xx12 UL Window Table Index
0029xx13 CS Window Scale
0029xx20 CS Pixel Quality Code
0029xx22 IS Pixel Quality Value
0029xx50 CS Archive Code
0029xx51 CS Exposure Code
0029xx52 IS Sort Code
0029xx53 CS Remote Copy Code
0029xx60 IS Splash
0051xx10 LO Image Text
6021xx00 CS Image Graphics Format Code
6021xx10 OB Image Graphics
7FE1xx00 OB Binary Data`,"SIEMENS CM VA0  COAD":"0019xx3D LO Reading Code RZ2 Comment 2","SIEMENS CM VA0  LAB":`0009xx10 LO Generator Identification Label
0009xx11 LO Gantry Identification Label
0009xx12 LO XRay Tube Identification Label
0009xx13 LO Detector Identification Label
0009xx14 LO DAS Identification Label
0009xx15 LO SMI Identification Label
0009xx16 LO CPU Identification Label
0009xx20 SH Header Version`,"SIEMENS CM VA0  OST":`6023xx00 LO Osteo Contour Comment
6023xx10 SS Osteo Contour Buffer`,"SIEMENS CSA ENVELOPE":`0029xx10 OB syngo Report Data
0029xx11 OB syngo Report Presentation`,"SIEMENS CSA HEADER":`0029xx08 CS CSA Image Header Type
0029xx09 LO CSA Image Header Version
0029xx10 OB CSA Image Header Info
0029xx18 CS CSA Series Header Type
0029xx19 LO CSA Series Header Version
0029xx20 OB CSA Series Header Info`,"SIEMENS CSA NON-IMAGE":`0029xx08 CS CSA Data Type
0029xx09 LO CSA Data Version
0029xx10 OB CSA Data Info
7FE1xx10 OB CSA Data`,"SIEMENS CSA REPORT":`0029xx08 CS syngo Report Type
0029xx09 LO syngo Report
0029xx15 US SR Variant
0029xx17 UI SC SOP Instance UID`,"SIEMENS CT VA0  COAD":`0019xx10 IS Distance Source to SourceSide Collimator
0019xx11 IS Distance Source to DetectorSide Collimator
0019xx20 IS Number of Possible Channels
0019xx21 IS Mean Channel Number
0019xx22 DS Detector Spacing
0019xx23 DS Detector Center
0019xx24 DS Reading Integration Time
0019xx50 DS Detector Alignment
0019xx52 DS Table Feed
0019xx54 DS Rotation Time
0019xx60 DS Focus Alignment
0019xx65 UL Focal Spot Deflection Amplitude
0019xx66 UL Focal Spot Deflection Phase
0019xx67 UL Focal Spot Deflection Offset
0019xx70 DS Water Scaling Factor
0019xx71 DS Interpolation Factor
0019xx80 CS Patient Region
0019xx82 CS Patient Phase of Life
0019xx90 DS Osteo Offset
0019xx92 DS Osteo Regression Line Slope
0019xx93 DS Osteo Regression Line Intercept
0019xx94 IS Osteo Standardization Code
0019xx96 IS Osteo Phantom Number
0019xxA0 DS Spiral Location Begin
0019xxA1 DS Spiral Location End
0019xxA2 CS Spiral z Profile
0019xxA3 CS Spiral Reconstruction Direction
0019xxA4 DS Spiral Reconstruction Increment
0019xxA5 DS Scan Tilt Plane Distance
0019xxA6 UL Mode Processing Step Mask
0019xxA7 UL Mode Processing Control Mask
0019xxA8 UL Mode Master Mask
0019xxA9 IS Mode Store Step
0019xxAA CS Focus Size Type
0019xxAB IS Mode Adaptive Filter Kind
0019xxAC IS Mode MBH Kind
0019xxAD IS Mode Balancing Kind
0019xxAE IS Number of Readings per Rotation
0019xxAF DS Correction Table Reference Time
0019xxB0 DS Feed per Rotation
0019xxBD IS Pulmo Trigger Level
0019xxBE DS Expiratoric Reserve
0019xxBF DS Vital Capacity
0019xxC0 DS Pulmo Water
0019xxC1 DS Pulmo Air
0019xxC2 DA Pulmo Date
0019xxC3 TM Pulmo Time`,"SIEMENS CT VA0  GEN":`0019xx10 DS Source Side Collimator Aperture
0019xx11 DS Detector Side Collimator Aperture
0019xx20 IS Exposure Time current
0019xx21 IS Exposure current
0019xx25 DS Generator Power current
0019xx26 DS Generator Voltage current
0019xx40 UL Master Control Mask
0019xx42 US Processing Mask
0019xx44 UL IRS Data Number
0019xx45 UL IRS Data Length
0019xx62 IS Number of Virtual Channels
0019xx70 IS Number of Reading
0019xx71 CS Reading Code
0019xx74 IS Number of Projections
0019xx75 IS Number of Bytes
0019xx80 IS Reconstruction Algorithm Set
0019xx81 IS Reconstruction Algorithm Index
0019xx82 LO Regeneration Software Version
0019xx84 IS Multiscan Reconstruction Increment
0019xx85 IS Multiscan Reconstruction Width
0019xx88 IS Range Number
0021xx10 IS Rotation Angle
0021xx11 IS Start Angle
0021xx20 IS Scan
0021xx30 IS Tube Position
0021xx32 DS Length of Topogram
0021xx34 DS Correction Factor
0021xx36 DS Maximum Table Position
0021xx40 IS Table Move Direction Code
0021xx45 IS VOI Start Row
0021xx46 IS VOI Stop Row
0021xx47 IS VOI Start Column
0021xx48 IS VOI Stop Column
0021xx49 IS VOI Start Slice
0021xx4A IS VOI Stop Slice
0021xx50 IS Vector Start Row
0021xx51 IS Vector Row Step
0021xx52 IS Vector Start Column
0021xx53 IS Vector Column Step
0021xx60 IS Range Type Code
0021xx62 IS Reference Type Code
0021xx70 DS Object Orientation
0021xx72 DS Light Orientation
0021xx75 DS Light Brightness
0021xx76 DS Light Contrast
0021xx7A IS Overlay Threshold
0021xx7B IS Surface Threshold
0021xx7C IS Grey Scale Threshold
0021xxA0 IS Field of Interest
0021xxA1 CS Image Filter Label
0021xxA2 CS Exemplary Element 1
0021xxA3 IS Exemplary Element 2
0021xxA4 LO Exemplary Element 3
0021xxA5 IS Reference Data Set 1
0021xxA6 IS Reference Data Set 2
0021xxA7 LO Window Program Name`,"SIEMENS CT VA0  IDE":`0009xx10 LO SOMATOM Software Name
0009xx30 CS Data Set Subtype 1
0009xx31 SH Data Set Subtype 2
0009xx32 SH Data Set Subtype 3
0009xx33 SH Data Set Subtype 4
0009xx34 SH Data Set Subtype 5
0009xx40 LO Directory Text
0009xx42 LO Exposure Time Text
0009xx50 DA Scan Date
0009xx51 TM Scan Time`,"SIEMENS CT VA0  ORI":`0009xx20 LO Original Data Set Owner
0009xx30 SH Original Modality`,"SIEMENS CT VA0  ORMR":`0021xx80 DS Repetition Time
0021xx81 DS Echo Time
0021xx82 DS Inversion Time
0021xx83 IS Number of Averages
0021xx84 DS Imaging Frequency
0021xx85 LO Imaged Nucleus
0021xx86 IS Echo Number
0021xx90 DS Flip Angle`,"SIEMENS CT VA0  OST":`6021xx00 LO Osteo Contour Comment
6021xx10 US Osteo Contour Buffer`,"SIEMENS CT VA0  RAW":`0021xx10 UL Creation Mask service
0021xx20 UL Evaluation Mask service
0021xx30 US Extended Processing Mask
0021xx40 UL Manipulation Mask
0021xx41 UL Composition Mask
0021xx42 UL Alteration Mask
0021xx43 UL Generation Mask
0021xx44 UL Function Mask
0021xx50 CS Mode Mirroring Code`,"SIEMENS DFR.01":`0021xx10 US Graphic Evaluation Mask
0021xx11 US Type 1st Graphic Element
0021xx12 LO Description 1st Graphic Element
0021xx13 US Type 2nd Graphic Element
0021xx14 LO Description 2nd Graphic Element
0021xx15 US Type 3rd Graphic Element
0021xx16 LO Description 3rd Graphic Element
0021xx17 US Type 4th Graphic Element
0021xx18 LO Description 4th Graphic Element
0021xx19 US Type 5th Graphic Element
0021xx20 LO Description 5th Graphic Element
0021xx21 US Type 6th Graphic Element
0021xx22 LO Description 6th Graphic Element
0021xx23 US Type 7th Graphic Element
0021xx24 LO Description 7th Graphic Element
0021xx25 US Type 8th Graphic Element
0021xx26 LO Description 8th Graphic Element
0021xx27 US Type 9th Graphic Element
0021xx28 LO Description 9th Graphic Element
0021xx29 US Type 10th Graphic Element
0021xx30 LO Description 10th Graphic Element`,"SIEMENS DFR.01 MANIPULATED":`0017xx11 US Window Width Native Current
0017xx12 US Window Center Native
0017xx14 US Window Width Subtraction Current
0017xx15 US Window Center Subtraction Current
0017xx25 DS Edge Enhancement Native Current
0017xx27 DS Edge Enhancement Subtraction Current
0017xx29 IS Edge Enhancement %
0017xx30 IS Harmonization %
0017xx31 US DSA Representation Current
0017xx32 US Number of Mask Current
0017xx33 US RightLeft Mark Current
0017xx35 US Number of Series Representative
0017xx37 US Rectangle Shutter Horizontal Current
0017xx38 US Rectangle Shutter Vertical Aktuell
0017xx71 LO Landmark Current
0017xx72 US Zoom Factor
0017xx73 US Roam Horizontal
0017xx74 US Roam Vertical
0017xx77 IS Pixel Shift Horizontal
0017xx78 IS Pixel Shift Vertical
0017xx79 US Image Flip
0017xx7A US Invers Current
0017xx83 SH Documentation Flag
0017xx84 LO Right Marker
0017xx91 US Summation Count Filling
0017xx92 US Summation Count Mask
0017xx93 US PeakOp Start
0017xx94 US PeakOp End
0017xxA0 IS Cine Rate
0017xxA1 LO Image Name
0017xxA2 LO Image Name Extension 1
0017xxA3 LO Image Name Extension 2`,"SIEMENS DFR.01 ORIGINAL":`0017xx10 CS Image Type
0017xx11 US Window Width Native Original
0017xx12 US Window Center Native
0017xx14 US Window Width Subtraction Original
0017xx15 US Window Center Subtraction Original
0017xx16 US LUT Number for Autowindow
0017xx21 US Edge Enhancement Kernelsize Original
0017xx22 US Edge Enhancement Mode Original
0017xx23 US Edge Enhancement LUTs Original
0017xx24 US Filter Type Native Original
0017xx25 DS Edge Enhancement Native Original
0017xx26 US Filter Type Subtraction Original
0017xx27 DS Edge Enhancement Subtraction Original
0017xx31 US DSA Representation Original
0017xx32 US Number of Maske Original
0017xx33 US RightLeft Mark Original
0017xx34 DS Slice Position
0017xx37 US Rectangle Shutter Horizontal Original
0017xx38 US Rectangle Vertical Original
0017xx41 DS Dose
0017xx42 DS Dose Area Product
0017xx43 US Focus
0017xx44 US SDM
0017xx45 DS Image Intensifer Format
0017xx46 DS Density Correction
0017xx47 LO Exposure Curves
0017xx49 LO Organ Program Name
0017xx4A IS Count of Images in Series
0017xx51 US Image Intensifier Zoom
0017xx52 UL ROSA Receiver ErrCount
0017xx61 US Table Position Peri
0017xx62 US Series Numbers of Petri
0017xx71 LO Landmark Original
0017xx7A US Invers Original
0017xxB1 CS L2 Image
0017xxB2 IS L2 Acquisition Monitor
0017xxC1 LO Folder UID
0017xxC2 LO Series UID
0017xxC3 LO Subseries UID`,"SIEMENS DFR.01 SERVICE":`0021xx10 US 1 Plot
0021xx11 US Width 1 Plot
0021xx12 US 2 Plot
0021xx13 US Width 2 Plot
0021xx20 US xCoordinate Region of Interest
0021xx21 US yCoordinate Region of Interest
0021xx22 US Width Region of Interest
0021xx23 US Height Region of Interest`,"SIEMENS DLR.01":`0019xx10 LO Measurement Mode
0019xx11 LO Image Type
0019xx15 LO Software Version
0019xx20 LO MPM Code
0019xx21 LO Latitude
0019xx22 LO Sensitivity
0019xx23 LO EDR
0019xx24 LO l fix
0019xx25 LO s fix
0019xx26 LO Preset Mode
0019xx27 LO Region
0019xx28 LO Subregion
0019xx30 LO Orientation
0019xx31 LO Mark on Film
0019xx32 LO Rotation on DRC
0019xx40 LO Reader Type
0019xx41 LO Sub Modality
0019xx42 LO Reader Serial Number
0019xx50 LO Cassette Scale
0019xx51 LO Cassette Matrix
0019xx52 LO Cassette Submatrix
0019xx53 LO Barcode
0019xx60 LO GT Contrast Type
0019xx61 LO GA Rotation Amount
0019xx62 LO GC Rotation Center
0019xx63 LO GS Density Shift
0019xx64 US RN Frequency Rank
0019xx65 LO RE Frequency Enhancement
0019xx66 LO RT Frequency Type
0019xx67 LO Kernel Length
0019xx68 UL Kernel Mode
0019xx69 UL Convulsion Mode
0019xx70 LO PLA Source
0019xx71 LO PLA Destination
0019xx75 LO UID Original Image
0019xx76 LO Filterset
0019xx80 LO Reader Header
0019xx90 LO PLA of Secondary Destination
0041xx10 US Number of Hardcopies
0041xx20 CS Film Format
0041xx30 LO Film Size
0041xx31 LO Full Film Format`,"SIEMENS ISI":`0003xx08 US ISI Command Field
0003xx11 US Attach ID Application Code
0003xx12 UL Attach ID Message Count
0003xx13 DA Attach ID Date
0003xx14 TM Attach ID Time
0003xx20 US Message Type
0003xx30 DA Max Waiting Date
0003xx31 TM Max Waiting Time
0009xx01 UN RIS Patient Info IMGEF
0009xx14 SQ RIS Patient Info IMGEF
0011xx03 LO Patient UID
0011xx04 LO Patient ID
0011xx0A LO Case ID
0011xx22 LO Request ID
0011xx23 LO Examination UID
0011xx41 LO Medical Alerts
0011xx42 LO Contrast Allergy
0011xxA1 DA Patient Registration Date
0011xxA2 TM Patient Registration Time
0011xxB0 LO Patient Last Name
0011xxB2 LO Patient First Name
0011xxB4 CS Patient Hospital Status
0011xxBC LO Current Location Time
0011xxC0 CS Patient Insurance Status
0011xxD0 LO Patient Billing Type
0011xxD2 LO Patient Billing Address
0031xx12 LO Examination Reason
0031xx30 DA Requested Date
0031xx32 TM Worklist Request Start Time
0031xx33 TM Worklist Request End Time
0031xx4A TM Requested Time
0031xx80 LO Requested Location
0055xx46 PN Current Ward
0193xx02 LO RIS Key
0307xx01 SQ RIS Worklist IMGEF
0309xx01 SQ RIS Report IMGEF
4009xx01 LO Report ID
4009xx20 CS Report Status
4009xx30 DA Report Creation Date
4009xx70 PN Report Approving Physician
4009xxE0 LO Report Text
4009xxE1 LO Report Author
4009xxE2 PN Report Transcriber
4009xxE3 PN Reporting Radiologist`,"SIEMENS MED":`0009xx10 LO Recognition Code
0009xx30 US Byte Offset of Original Header
0009xx31 US Length of Original Header
0009xx40 US Byte Offset of Pixel Matrix
0009xx41 UL Length of Pixel Matrix
0009xxF5 LO PDM EFID Placeholder
0009xxF6 LO PDM Data Object Type Extension
0021xx10 DS Zoom
0021xx11 DS Target
0021xx12 IS Tube Angle During Topogram
0021xx20 US ROI Mask`,"SIEMENS MED DISPLAY":`0029xx04 CS Photometric Interpretation
0029xx10 US Rows
0029xx11 US Columns
0029xx50 US Origin
0029xx99 LO Shutter Type
0029xxA0 US Rows of Rectangular Shutter
0029xxA1 US Columns of Rectangular Shutter
0029xxA2 US Origin of Rectangular Shutter
0029xxB0 US Radius of Circular Shutter
0029xxB2 US Origin of Circular Shutter
0029xxC1 US Contour of Irregular Shutter`,"SIEMENS MED ECAT FILE INFO":`0021xx00 OB ECAT_Main_Header
0021xx01 OB ECAT_Image_Subheader`,"SIEMENS MED HG":`0029xx10 US List of Group Numbers
0029xx15 LO List of Shadow Owner Codes
0029xx20 US List of Element Numbers
0029xx30 US List of Total Display Length
0029xx40 LO List of Display Prefix
0029xx50 LO List of Display Postfix
0029xx60 US List of Text Position
0029xx70 LO List of Text Concatenation`,"SIEMENS MED MG":`0029xx10 US List of Group Numbers
0029xx15 LO List of Shadow Owner Codes
0029xx20 US List of Element Numbers
0029xx30 US List of Total Display Length
0029xx40 LO List of Display Prefix
0029xx50 LO List of Display Postfix
0029xx60 US List of Text Position
0029xx70 LO List of Text Concatenation`,"SIEMENS MED NM":`0009xx80 LO Main Acquisition View
0011xx10 CS Organ System
0017xx20 CS Scanning Sequence
0017xx60 DS KVP
0019xx01 SS Number of detectors
0019xx02 SS Number of scalers
0019xx03 SS Scaler Index
0019xx04 DS Radionuclide Units
0019xx05 DS Radiopharmaceutical
0019xx06 FL Display Magnification
0019xx07 SL Scaler Counts
0019xx08 SS Processed Flag 0 Raw 1 Process
0019xx09 SS MicroDELTA Parameter Blocks
0019xx0A LO MicroDELTA File Extension
0019xx0B LO MicroDELTA Write ID
0019xx0C SS MicroDELTA Write Version
0019xx0D CS MicroDELTA Mode
0019xx0E LO MicroDELTA ESFR
0019xx0F SL Siemens ICON Data Type
0019xx10 OW MicroDELTA Expansion Blocks
0019xx11 CS MicroDELTA Version
0019xx12 LO MicroDELTA Trend
0019xx13 SS MicroDELTA Number of Overlays
0019xx14 SS MicroDELTA Overlay Block
0019xx15 SS MicroDELTA Color Table Extra
0019xx16 SS Number of Views
0019xx17 SS MicroDELTA Thyroid Markers
0019xx18 SS MicroDELTA Color Table Used
0019xx19 SS Save Screen Flag 1 SaveScreen
0019xx1A SS MicroDELTA Overlay Map
0019xx1B SS SGI Converted LookUp Table
0019xx1C SS MicroDELTA Mystery1
0019xx1D SS MicroDELTA Mystery2
0019xx20 FL Time of Lasix Administration
0019xx21 FL Lasix Dose mg
0019xx22 FL Bladder Esidual Volume cc
0019xx23 SS Bladder Image Extension
0019xx24 FL Serum Creatinine mg/dl
0019xx25 FL TER
0019xx26 FL TER Lower Limit
0019xx27 FL Body Surface Area m2
0019xx30 FL CTQ Normal Margin
0019xx31 FL CTQ Abnormal Sagittal Margin
0019xx32 FL CTQ Abnormal Oblique Margin
0019xx41 SS Accepted Beats
0019xx42 SS Rejected Beats
0019xx43 SS Percent of R-R Interval Framed
0019xx44 SS Beats Rejected Post PVC
0019xx45 FL Trigger Source
0019xx47 FL Beat Rejection Parameter
0019xx48 SH Rejection Scheme
0019xx49 FL PVC Threshold msec
0019xx4A SS Framing Mode 1 Forward 2 F/B
0019xx4B SS Autobeat Window 0 No 1 Yes
0019xx4C FL MicroDELTA Acquisition Time per Window msec
0019xx4E SS CTQ Unknown Entry Count
0019xx4F SS CTQ Matrix Size
0019xx50 SS CTQ has been used
0019xx51 SS CTQ Male Entry Count
0019xx52 SS CTQ Female Entry Count
0019xx53 SS CTQ Stress/Rest Time Delay
0019xx54 CS CTQ Time Delay Units
0019xx55 SS CTQ Min Oblique Stack Count
0019xx56 SS CTQ Max Oblique Stack Count
0019xx57 SS CTQ Min Sagittal Stack Count
0019xx58 SS CTQ Max Sagittal Stack Count
0019xx59 SS CTQ Min Radius Percent
0019xx5A UL CTQ Find Max or Average Flag
0019xx5B SS CTQ Basal Slice Index Offset
0019xx5C SS CTQ Starting Line Index
0019xx5D SS CTQ Line Counts
0019xx5E SS CTQ Radii Counts
0019xx5F SS CTQ Radial Angle Increment
0019xx60 SS Whole Body Processed Flag 0:Raw 1:Img1-Img2 2:Im
0019xx61 SS Whole Body View
0019xx62 SS WB Display Field Length in cm
0019xx63 SS WB Scan Length in cm
0019xx64 SS WB Scan Speed cm/min
0019xx65 SS WB Scan Speed Mode 0 Manual 1 Auto
0019xx66 SS WB Scan Start 0 Head 1 Feet
0019xx67 SS WB Scan Direction 0 Lt to Rt 1 Rt to Lt
0019xx68 FL WB Aperature Width in cm
0019xx69 SS WB Number of Passes
0019xx6A SS WB Scan Time msec
0019xx6B FL WB Anterior kCounts View 1
0019xx6C FL WB Anterior kCounts View 2
0019xx6D FL WB Count Density
0019xx6E SS WB Reference View Flag 1 Ref
0019xx6F FL WB Coun Density Speed cm/min
0019xx70 CS WB Scan Type
0019xx71 LO WB IRIS Corr. File Name
0019xx72 FL WB Posterior kCounts View 1
0019xx73 FL WB Posterior kCounts View 2
0019xx74 SS WB Ant View Status No Img 1 Complete 2 Aborted
0019xx75 SS WB Post View Status No Img 1 Complete 2 Aborted
0019xx76 SS WB Post Scan Time msec
0019xx77 SS WB Ant Pixel Overflow 1 Yes
0019xx78 SS WB Post Pixel Overflow 1 Yes
0019xx7F SS Segment Type 0 Segments 2 Time/Segment
0019xx80 SS Number of Segments
0019xx81 SS PVC Rejection Flag 1 Reject
0019xx82 SL Total Counts Framed
0019xx83 SS Total Beats Framed
0019xx84 SS Present Time of Day
0019xx85 SS Framed Counts
0019xx86 SS Time per Segment msec
0019xx87 LT BBA Miscellaneous Info
0019xx88 SL Tolerance %
0019xx89 SS SWG
0019xx8A SL R-R Interval msec
0019xx8D SL Total Counts in Acquisition
0019xx8E SL Rejection Type
0019xx91 FL Phase Total Counts
0019xx92 SL Phase Pause msec
0019xx93 SL Phase Start msec
0019xx94 SS Window Center Method 0 Avg 1 Peak
0019xx95 SS Number of Beats to Average
0019xx96 FL Histogram Bin Interval msec
0019xx97 SS Counts in Peak Bin
0019xxA0 SS VPDs Detected
0019xxA1 SS Number of Phases
0019xxA2 SL Requested Frame Duration msec
0019xxA3 SL Frames per Phase
0019xxA4 SL Frame Pause msec
0019xxA5 SS Number of repeats per phase
0019xxA6 SS Cycles per repeat
0019xxA7 SL Repeat start time
0019xxA8 SL Repeat stop time
0019xxA9 SL Effective repeat time
0019xxAA SS Acquired cycles per repeat
0019xxC0 FL Head Tilt degrees
0019xxC1 SS Uniformity Correction Flag
0019xxC2 SS Overflow Flag
0019xxF0 FL Pixel Dimensions
001Fxx50 DS Location RET
0021xx00 OB ECAT File Menu Header
0021xx01 OB ECAT File Subheader
0031xx01 LO Camera Name
0031xx03 FL External Zoom
0031xx04 FL CCD Energy Level
0031xx05 SS CCD Window Width
0031xx06 FL CCD Window Offset
0031xx07 SS CCD Peaking Mode
0031xx08 LO CCD Autopeak Function
0031xx09 SS CCD Count Rate Mode
0031xx0A SS Analog Output Device
0031xx0B SS Communication Type
0031xx0C SS Control Unit 1 ICON 2 DOT 3 ScintiView
0031xx0D SS WAM Mode
0031xx0E SS Event Control Mode
0031xx0F FL Zoom X Offset 0.1 mm
0031xx10 FL Zoom Y Offset 0.1 mm
0031xx11 SS Gantry Zero Position
0033xx00 FL Flood correction Matrix Det 1 up to SR 2.0
0033xx01 FL Flood correction Matrix Det 2 up to SR 2.0
0033xx10 FL COR Data for Detector 1
0033xx11 FL COR Data for Detector 2
0033xx14 FL MHR ( Y-Shift) data for detector 1
0033xx15 FL MHR ( Y-Shift) data for detector 2
0033xx18 FL NCO Data for detector 1
0033xx19 FL NCO Data for detector 2
0033xx20 FL Bed correction angle
0033xx21 FL Gantry correction angle
0033xx22 SS Bed U/D correction data
0033xx24 FL Backprojection angle head 1
0033xx25 FL Backprojection angle head 2
0033xx28 SL Number of point sources used for NCO and MHR
0033xx29 FL Crystal thickness
0033xx30 LO Preset name used for acquisition
0033xx31 FL Camera config angle
0033xx32 LO Crystal type Startburst or not
0033xx33 SL Gantry step for COIN acquisitions
0033xx34 FL Bed step for wholebody or Coin acquisitions
0033xx35 FL Weight factor table for coincidence acquisitions
0033xx36 FL Transaxial acceptance width for coincidence
0033xx37 SL Starburst flags
0033xx38 FL Pixel scale factor
0035xx00 LO Specialized tomo type
0035xx01 LO Energy window type
0035xx02 SS Start and end row illuminated by wind position
0035xx03 LO Blank scan image for profile
0035xx04 SS Repeat number of the original dynamic SPECT
0035xx05 SS Phase number of the original dynamic SPECT
0037xx00 OW Flood correction matrix Detector 1
0037xx80 OW Flood correction matrix Detector 2
0039xx00 LT Toshiba CBF activity results
0041xx21 LO Text Relating to Data Object
0041xx30 DA Folder Creation Date
0041xx32 TM Folder Creation Time
0041xx34 DA Folder Modification Date
0041xx36 TM Folder Modification Time
0041xx40 LO Folder Owner Name
0041xx50 SS Folder Status
0041xx70 SL Number of Images in Folder
0041xx71 SL Number of Non-Image Objects
0051xx10 SS Number of Windows
0051xx11 SS Average Heart Rate BPM
0051xx12 SS Accepted Beats in Window
0051xx13 SS Average R-R Interval msec
0051xx14 SS Window Width %
0051xx15 SL Hottest Pixel in Window
0051xx18 SL Total Counts in Window
0053xx01 SS Terminate on Pixel Overflow Flag 1 Terminate
0053xx02 SS Terminate on List Buffer Overflow Flag
0053xx03 SS First Frame by Counts
0053xx10 SS Elapsed Time Start Condition 0 None 1 Any 2 All
0053xx11 SL Elapsed Time Start msec
0053xx12 SS Count Rate Start Condition 0 None 1 Any 2 All
0053xx13 SL Count Rate Start
0053xx14 SS Start Heart Beat Count Condition 0 None 1 Any 2
0053xx15 SL Start Heart Beat Count
0053xx16 SS Start Heart Rate Threshold Condition
0053xx17 SS Start Heart Rate Increasing Flag
0053xx18 SL Start Heart Rate
0053xx19 SL Manual Stop Flag 0 No 1 Yes
0053xx1A SS Elapsed Time Stop Condition 0 None 1 Any 2 All
0053xx1B SL Elapsed Time Stop
0053xx1C SS Stop Heart Beat Count Condition 0 None 1 Any 2 A
0053xx1D SL Stop Heart Beat Count
0053xx30 SS Info Density Stop Condition
0053xx31 SS Info Density Stop Scaler
0053xx32 SS Info Density Stop Region
0053xx33 SL Info Density Stop Count
0053xx40 SS Stop Condition Status 0 None 1 Any 2 All
0053xx41 SL Stop Count
0053xx42 SS Stop Count Condition Status 0 None 1 Any 2 All
0053xx43 SL Stop Time
0053xx44 SS Stop Time Condition Status 0 None 1 Any 2 All
0055xx04 SS Prompt window width
0055xx05 SS Random window width
0055xx20 SS Flood Corr. Flag 1 Corr
0055xx21 DS Flood Acquisition Date
0055xx30 SS COR Corr. Flag 1 Corr
0055xx31 DA COR Acquisition Date
0055xx38 OW COR Data
0055xx40 SS Noncircular Orbit Flag 1 NCO
0055xx48 FL NCO Values
0055xx50 SS Prone Flag 0 Supine 1 Prone
0055xx51 SS Orbit 0 Circular 1 Elliptical
0055xx52 SS Total Rotation in Degrees
0055xx53 CS Zero Location (T=Top B=Bottom)
0055xx54 FL Angular Step
0055xx55 FL Start Angle
0055xx56 SS Decay Corr. Flag 1 Corr
0055xx57 SS Scatter Corr. Flag 1 Corr
0055xx58 FL Radial Map Info in 0.1 mm Inc.
0055xx59 CS Direction H HeadIn F FeetIn
0055xx5A FL Table Traverse cm
0055xx5B SS Multiplexor Flag 1 Multiplexed
0055xx5C DS Pixel Acquisition Date
0055xx5D SS Angle Type 1 360o 2 128 Steps
0055xx5E SL Orbit Definition
0055xx5F FL Arm Length in cm
0055xx60 SS Auto Window Beats
0055xx61 SS Non-gated File Extension
0055xx64 SS TIC Error Values
0055xx65 SS X1
0055xx66 SS Y1
0055xx67 SS X2
0055xx68 SS Y2
0055xx69 SS X3
0055xx6A SS Y3
0055xx6B SS X4
0055xx6C SS Y4
0055xx6D SS Pixel Size Flag 1 Valid Size
0055xx70 FL X Focal Length
0055xx71 FL Y Focal Length
0055xx72 FL X Gains
0055xx73 FL Y Gains
0055xx74 FL X Offset
0055xx75 FL Y Offset
0055xx76 FL X Principal Ray
0055xx77 FL Y Principal Ray
0055xx78 FL Total Flood Counts
0055xx7E FL Collimator thickness
0055xx7F FL Collimator angular resolution
0055xx80 SS File Altered Flag 1 Altered
0055xx81 SS Raw Data Extension
0055xx82 SS Sagittal Extension
0055xx83 SS Coronal Extension
0055xx84 SS Transverse Extension
0055xx85 SS Volume Rendered Extension
0055xx86 SL Plane of Transverse Bottom Slice
0055xx87 SL Plane of Transverse Top Slice
0055xx88 SL Slice Step in Pixels
0055xx8A SL Y-Axis Smooth Slice Weights
0055xx8B SL Number of Transverse Slices
0055xx8C SS Attenuation Flag 1 Chang 2 Sorenson
0055xx8D SS Sagittal Right Limit
0055xx8E SS Sagittal Left Limit
0055xx8F SS Coronal Posterior Limit
0055xx90 SS Coronal Anterior Limit
0055xx91 SS Isotope Used in Reconstruction
0055xx93 FL Filter Cutoff Frequency
0055xx94 FL Filter Alpha Coefficient
0055xx95 FL Filter Order
0055xx96 FL Attenuation Coefficient
0055xx97 SS Percent Ray
0055xx98 SS Astigmatic Collimator 1 Neuro 2 Cardiac
0055xx99 SS XP0
0055xx9A SS ZP0
0055xx9B SS XP1
0055xx9C SS ZP1
0055xx9D FL Rotation Matrix
0055xx9E FL X0
0055xx9F FL X1
0055xxA0 FL Y0
0055xxA1 FL Y1
0055xxA2 FL Z0
0055xxA3 FL Z1
0055xxA4 SS Transverse Scale
0055xxA5 FL Pixel Size X Direction mm
0055xxA6 FL Pixel Size Y Direction mm
0055xxA7 SS Regions File Extension
0055xxA8 SS Gated SPECT Bins Reconstructed
0055xxA9 SS Vertical Oblique Image
0055xxB0 SS Oblique Region First Slice
0055xxB1 SS Oblique Region Last Slice
0057xx01 LO e.soft DICOM original image type
0057xx02 FL Dose calibration factor
0057xx03 LO Units
0057xx04 LO Decay correction
0057xx05 SL Radio nuclide half life
0057xx06 FL Rescale intercept
0057xx07 FL Rescale Slope
0057xx08 FL Frame reference time
0057xx09 SL Number of Radiopharmaceutical information seq
0057xx0A FL Decay factor
0057xx0B LO Counts source
0057xx0C SL Radio Nuclide positron fraction
0057xx10 SS Low Count
0057xx20 SS Vertical Oblique Image
5001xx02 SL Number of Points
5001xx03 FL Minimal Value on X-Axis
5001xx04 FL Maximal Value on X-Axis
5001xx05 FL Minimal Value on Y-Axis
5001xx06 FL Maximal Value on Y-Axis
5001xx07 LO Curve Name
5001xx08 LO Curve Function Label
5001xx09 SH X Axis Label
5001xx0A SH Y Axis Label
5001xx0B OW Curve Data
7FE1xx10 OW Compressed Pixel Data
7FE3xx00 UL Length of Group 0x7FE3
7FE3xx14 SL Lowest Pixel Value in THIS Frame
7FE3xx15 SL Highest Pixel Value in THIS Frame
7FE3xx16 SL Total Counts in THIS Frame
7FE3xx17 SL Duration of THIS Frame msec
7FE3xx18 FL Frame Angle
7FE3xx19 LO Frame Name
7FE3xx1A FL View Number
7FE3xx1B SS Pixel Overflow Flag 1 Pixel Overflow
7FE3xx1C SS Buffer Overflow Flag 1 Buffer Overflow
7FE3xx1E SL Start Time of THIS Frame From Start of Study
7FE3xx1F SL ROI Maximum Pixel Value
7FE3xx20 SL ROI Average Pixel Value
7FE3xx21 SL ROI Total Counts
7FE3xx22 SL ROI Total Pixels
7FE3xx23 SL ROI Center Coordinates
7FE3xx24 LO ROI Name
7FE3xx25 SS ROI Data`,"SIEMENS MED OCS ACKNOWLEDGE FLAG":"0039xx81 IS Acknowledge Flag","SIEMENS MED OCS AE TITLE":"0039xx79 CS AE Title","SIEMENS MED OCS CALIBRATION DATE":"0039xx81 CS Calibration Date","SIEMENS MED OCS CBT ARC INCREMENT":"0039xx84 IS Arc Increment","SIEMENS MED OCS CBT ENDING GANTRY ANGLE":"0039xx83 DS Ending Projection Angle","SIEMENS MED OCS CBT MISSING PROJECTION FRAMES":"0039xx91 IS Missing Projection Frames","SIEMENS MED OCS CBT PATIENT_ORIENTATION":"0039xx93 CS Patient Orientation","SIEMENS MED OCS CBT PROJECTION GANTRY POSITIONS":"0039xx86 DS Gantry Positions","SIEMENS MED OCS CBT RECON FILTER TYPE":"0039xx90 IS Reconstruction Filter Type","SIEMENS MED OCS CBT RECON NUM OF SLICES":"0039xx89 IS Number of Reconstruction Slices","SIEMENS MED OCS CBT RECON SLICE HEIGHT":"0039xx88 IS Reconstruction Slice Height","SIEMENS MED OCS CBT RECON SLICE WIDTH":"0039xx87 IS Reconstruction Slice Width","SIEMENS MED OCS CBT ROTATION DIRECTION":"0039xx85 CS Gantry Rotation Direction","SIEMENS MED OCS CBT STARTING GANTRY ANGLE":"0039xx82 DS Starting Projection Angle","SIEMENS MED OCS CBT TOTAL_MU":"0039xx96 DS Total MU delivered during Cone Beam","SIEMENS MED OCS COMMON EDGE":"0039xx83 IS Common Edge","SIEMENS MED OCS FIELD ID":"0039xx80 CS Field ID","SIEMENS MED OCS FIELD NAME":"0039xx79 CS Field Name","SIEMENS MED OCS FP Alignment Calibration Date / Time":"0039xx95 DT Flat Panel Alignment last calibration Date and Time","SIEMENS MED OCS I0 MU SCALE FACTOR":"0039xx97 IS I0-MU Scale Factor","SIEMENS MED OCS ICC MATRIX":"0039xx82 DS Image Center in Image Coordinates","SIEMENS MED OCS NUMBER OF FRAMES":"0039xx76 IS Number of Frames","SIEMENS MED OCS NUMBER OF SUB FRAMES":"0039xx77 IS Number of Sub-Frames","SIEMENS MED OCS PI ALIGNMENT IMAGE":"0039xx94 IS Alignment Offset Valid Flag","SIEMENS MED OCS PI VALID PIXEL MAP":"0039xx92 IS Valid Pixel Map Flag","SIEMENS MED OCS REFERENCE IMAGE":"0039xx76 UI Reference Image","SIEMENS MED OCS REFERENCE LOCKED":"0039xx88 IS Locked Flag","SIEMENS MED OCS SC IMG PIX SPC":"0039xx87 DS Non-RT Image Pixel Spacing","SIEMENS MED OCS SC IMG SAD":"0039xx86 DS Non-RT Image SAD","SIEMENS MED OCS SC IMG SID":"0039xx85 DS Non-RT Image SID","SIEMENS MED OCS SCALED IMG PIX SPC":"0039xx84 DS Scaled Image Pixel Spacing","SIEMENS MED OCS SITE NAME":"0039xx78 CS Site Name","SIEMENS MED OCS TABLE LATERAL POSITION":"0039xx98 DS Lateral Table Position","SIEMENS MED OCS TABLE LONGITUDINAL POSITION":"0039xx99 DS Longitudinal Table Position","SIEMENS MED OCS TABLE OFFSET":"0039xx78 DS Offset","SIEMENS MED OCS TABLE VERTICAL POSITION":"0039xx75 DS vertical Table Position","SIEMENS MED OCS TRANS MATRIX":"0039xx80 DS Transformation Matrix","SIEMENS MED SMS USG ANTARES":`0019xx00 SH Private Creator Version
0019xx03 UN Frame Rate
0019xx0C US Burned in Graphics
0019xx0D UN SieClear Index
0019xx20 UN B-Mode Submode
0019xx21 UN B-Mode Dynamic Range
0019xx22 UN B-Mode Overall Gain
0019xx23 UN B-Mode Res/Speed Index
0019xx24 UN B-Mode Edge Enhance Index
0019xx25 UN B-Mode Persistence Index
0019xx26 UN B-Mode Map Index
0019xx27 US ???
0019xx28 US ???
0019xx29 US ???
0019xx2A US B-Mode Tint Type
0019xx2D UN B-Mode Tint Index
0019xx2E UN ClarifyVE Index
0019xx3A UN Image Flag
0019xx40 UN Color Flow state
0019xx41 UN Color Flow Wall Filter Index
0019xx42 UN Color Flow Submode
0019xx43 UN Color Flow Overall Gain
0019xx44 UN Color Flow Res/Speed Index
0019xx46 UN Color Flow Smooth Index
0019xx47 UN Color Flow Persistence Index
0019xx48 UN Color Flow Map Index
0019xx49 UN Color Flow Priority Index
0019xx54 UN Color Flow Maximum Velocity
0019xx60 UN Doppler Dynamic Range
0019xx61 UN Doppler Overall Gain
0019xx62 UN Doppler Wall Filter
0019xx63 UN Doppler Gate Size
0019xx65 UN Doppler Map Index
0019xx66 UN Doppler Submode
0019xx69 UN Doppler Time/Freq Res Index
0019xx6A US Doppler Trace Inverted
0019xx6C US Doppler Tint Type
0019xx72 UN Doppler Tint Index
0019xx80 UN M-Mode Dynamic Range
0019xx81 UN M-Mode Overall Gain
0019xx82 UN M-Mode Edge Enhance Index
0019xx83 UN M-Mode Map Index
0019xx86 UN M-Mode Tint Type
0019xx87 UN M-Mode Submode
0019xx88 UN M-Mode Tint Index`,"SIEMENS MED SMS USG ANTARES 3D VOLUME":`0039xx00 UN Release Version
0039xx03 UN VolumeAcquisitionDuration
0039xx04 UN VolumeRawDataType
0039xx05 UN ScanType
0039xx06 UN ZlateralMin
0039xx07 UN ZlateralSpan
0039xx08 UN ZRadiusOfCurvature
0039xx09 UN WobbleCorrection
0039xx10 UN ScaleAlongWidth
0039xx11 UN ScaleAlongHeight
0039xx12 UN ScaleAlongDepth
0039xx13 UN BufferSize
0039xx14 UN AcquisitionRate
0039xx15 UN DepthMinCm
0039xx16 UN IsLeftRightFlippedEn
0039xx17 UN IsUpDownFlippedEn
0039xx18 UN IsVolumeGeomAccurate
0039xx19 UN BByteMaskOffset
0039xx20 UN BByteMaskSize
0039xx21 UN DepthMaxCm
0039xx22 UN AcqPlaneRotationDeg
0039xx23 UN BeamAxialSpan
0039xx24 UN BeamLateralMin
0039xx25 UN BeamLateralSpan
0039xx26 UN BeamAxialMin
0039xx27 UN NumDisplaySamples
0039xx28 UN DVolumeWidth
0039xx29 UN DVolumeDepth
0039xx30 UN DVolumeHeight
0039xx31 UN DVolumePosX
0039xx32 UN DVolumePosY
0039xx33 UN DVolumePosZ
0039xx34 UN DBeamAxialMin
0039xx35 UN DBeamAxialSpan
0039xx36 UN DBeamLateralMin
0039xx37 UN DBeamLateralSpan
0039xx38 UN NumOfVolumesInSequence
0039xx39 UN DByteMaskOffset
0039xx40 UN DByteMaskSize
0039xx50 UN PrivateCreatorVersionOfBookmark
0039xx51 UN BCutPlaneEnable
0039xx52 UN BMprColorMapIndex
0039xx53 UN BMprDynamicRangeDb
0039xx54 UN BMprGrayMapIndex
0039xx55 UN BVolumeRenderMode
0039xx56 UN BVrBrightness
0039xx57 UN BVrContrast
0039xx58 UN BVrColorMapIndex
0039xx59 UN BVrDynamicRangeDb
0039xx5A UN BVrGrayMapIndex
0039xx5B UN BVrOpacity
0039xx5C UN BVrThresholdHigh
0039xx5D UN BVrThresholdLow
0039xx5E UN BPreProcessFilterMix
0039xx5F UN CCutPlaneEnable
0039xx60 UN CFrontClipMode
0039xx61 UN CMprColorMapIndex
0039xx62 UN CMprColorFlowPriorityIndex
0039xx63 UN CVolumeRenderMode
0039xx64 UN CVrColorMapIndex
0039xx65 UN CVrColorFlowPriorityIndex
0039xx66 UN CVrOpacity
0039xx67 UN CVrThresholdHigh
0039xx68 UN CVrThresholdLow
0039xx69 UN VoiMode
0039xx6A UN VoiRotationOffsetDeg
0039xx6B UN VoiSizeRatioX
0039xx6C UN VoiSizeRatioY
0039xx6D UN VoiSizeRatioZ
0039xx6E UN VoiSyncPlane
0039xx6F UN VoiViewMode
0039xx70 UN VrOrientationA
0039xx71 UN MprOrientationA
0039xx72 UN VrOffsetVector
0039xx73 UN BlendingRatio
0039xx74 UN FusionBlendMode
0039xx75 UN QualityFactor
0039xx76 UN RendererType
0039xx77 UN SliceMode
0039xx78 UN ActiveQuad
0039xx79 UN ScreenMode
0039xx7A UN CutPlaneSide
0039xx7B UN WireframeMode
0039xx7C UN CrossmarkMode
0039xx7D UN MprDisplayType
0039xx7E UN VolumeDisplayType
0039xx7F UN LastReset
0039xx80 UN LastNonFullScreenMode
0039xx81 UN MprToolIndex
0039xx82 UN VoiToolIndex
0039xx83 UN ToolLoopMode
0039xx84 UN VolumeArbMode
0039xx85 UN MprZoomEn
0039xx86 UN IsVolumeZoomEn
0039xx87 UN ZoomLevelMpr
0039xx88 UN ZoomLevelVolume
0039xx89 UN IsAutoRotateEn
0039xx8A UN AutoRotateAxis
0039xx8B UN AutoRotateRangeIndex
0039xx8C UN AutoRotateSpeedIndex
0039xx8D UN CVrBrightness
0039xx8E UN CFlowStateIndex
0039xx8F UN BSubmodeIndex
0039xx90 UN CSubmodeIndex
0039xx91 UN DICOMAttrNameCutPlane
0039xx92 UN BookmarkChunkId
0039xx93 UN SequenceMinChunkId
0039xx94 UN SequenceMaxChunkId
0039xx95 UN VolumeRateHz
0039xx9A UN VoiPositionOffsetX
0039xx9B UN VoiPositionOffsetY
0039xx9C UN VoiPositionOffsetZ
0039xx9D UN VrToolIndex
0039xx9E UN ShadingPercent
0039xx9F UN VolumeType
0039xxA0 UN DICOMAttrNameVrQuadDisplayType
0039xxA1 UN DICOMAttrNameMprCenterLocation
0039xxE0 UN DICOMAttrNameSliceRangeType
0039xxE1 UN DICOMAttrNameSliceMPRPlane
0039xxE2 UN DICOMAttrNameSliceLayout
0039xxE3 UN DICOMAttrNameSliceSpacing
0039xxE4 UN DICOMAttrNameThinVrMode
0039xxE5 UN DICOMAttrNameThinVrThickness
0039xxE6 UN DICOMAttrNameVoiPivotX
0039xxE7 UN DICOMAttrNameVoiPivotY
0039xxE8 UN DICOMAttrNameVoiPivotZ
0039xxE9 UN DICOMAttrNameCTopVoiQuad`,"SIEMENS MED SMS USG S2000":`0019xx00 UN Private Creator Version
0019xx03 FD Frame Rate
0019xx0C US Burned in Graphics
0019xx0D SH SieClear Index
0019xx20 SH B-Mode Submode
0019xx21 FD B-Mode Dynamic Range
0019xx22 FD B-Mode Overall Gain
0019xx23 US B-Mode Res/Speed Index
0019xx24 US B-Mode Edge Enhance Index
0019xx25 US B-Mode Persistence Index
0019xx26 US B-Mode Map Index
0019xx27 US ??
0019xx28 US ??
0019xx29 US ??
0019xx2A US B-Mode Tint Type
0019xx2D US B-Mode Tint Index
0019xx2E SH ClarifyVE Index
0019xx3A UN Image Flag
0019xx3B LT IPDA/MDA Data
0019xx3C UT Thumbnail Data
0019xx40 UN Color Flow state
0019xx41 UN Color Flow Wall Filter Index
0019xx42 UN Color Flow Submode
0019xx43 UN Color Flow Overall Gain
0019xx44 UN Color Flow Res/Speed Index
0019xx46 UN Color Flow Smooth Index
0019xx47 UN Color Flow Persistence Index
0019xx48 UN Color Flow Map Index
0019xx49 UN Color Flow Priority Index
0019xx54 UN Color Flow Maximum Velocity
0019xx60 UN Doppler Dynamic Range
0019xx61 UN Doppler Overall Gain
0019xx62 UN S2000 Private Doppler Wall Filter
0019xx63 UN Attributes Doppler Gate Size
0019xx65 UN Doppler Map Index
0019xx66 UN Doppler Submode
0019xx69 UN Doppler Time/Freq Res Index
0019xx6A UN Doppler Trace Inverted
0019xx6C UN Doppler Tint Type
0019xx72 UN Doppler Tint Index
0019xx80 UN M-Mode Dynamic Range
0019xx81 UN M-Mode Overall Gain
0019xx82 UN M-Mode Edge Enhance Index
0019xx83 UN M-Mode Map Index
0019xx86 UN M-Mode Tint Type
0019xx87 UN M-Mode Submode
0019xx88 UN M-Mode Tint Index`,"SIEMENS MED SP DXMG WH AWS 1":`0041xx02 SH Reason for the Requested Procedure
0055xx01 LO Projection View Display String`,"SIEMENS MEDCOM HEADER":`0029xx08 CS MedCom Header Type
0029xx09 LO MedCom Header Version
0029xx10 OB MedCom Header Info
0029xx20 OB MedCom History Information
0029xx31 LO PMTF Information 1
0029xx32 UL PMTF Information 2
0029xx33 UL PMTF Information 3
0029xx34 CS PMTF Information 4
0029xx35 UL PMTF Information 5
0029xx40 SQ Application Header Sequence
0029xx41 CS Application Header Type
0029xx42 LO Application Header ID
0029xx43 LO Application Header Version
0029xx44 OB Application Header Info
0029xx50 LO Workflow Control Flags
0029xx51 CS Arch. Management Flag Keep Online
0029xx52 CS Arch. Mgmnt Flag Do Not Archive
0029xx53 CS Image Location Status
0029xx54 DS Estimated Retrieve Time
0029xx55 DS Data Size of Retrieved Images
0029xx70 SQ Siemens Link Sequence
0029xx71 AT Referenced Tag
0029xx72 CS Referenced Tag Type
0029xx73 UL Referenced Value Length
0029xx74 CS Referenced Object Device Type
0029xx75 OB Referenced Object Device Location
0029xx76 OB Referenced Object ID`,"SIEMENS MEDCOM HEADER2":"0029xx60 LO Series Workflow Status","SIEMENS MEDCOM OOG":`0029xx08 CS MedCom OOG Type
0029xx09 LO MedCom OOG Version
0029xx10 OB MedCom OOG Info`,"SIEMENS MR HEADER":`0019xx08 CS CSA Image Header Type
0019xx09 LO CSA Image Header Version ??
0019xx0A US NumberOfImagesInMosaic
0019xx0B DS SliceMeasurementDuration
0019xx0C IS B_value
0019xx0D CS DiffusionDirectionality
0019xx0E FD DiffusionGradientDirection
0019xx0F SH GradientMode
0019xx11 SH FlowCompensation
0019xx12 SL TablePositionOrigin
0019xx13 SL ImaAbsTablePosition
0019xx14 IS ImaRelTablePosition
0019xx15 FD SlicePosition_PCS
0019xx16 DS TimeAfterStart
0019xx17 DS SliceResolution
0019xx18 IS RealDwellTime
0019xx23 IS FMRIStimulInfo
0019xx25 FD RBMoCoTrans
0019xx26 FD RBMoCoRot
0019xx27 FD B_matrix
0019xx28 FD BandwidthPerPixelPhaseEncode
0019xx29 FD MosaicRefAcqTimes
0051xx08 CS CSA Image Header Type
0051xx09 LO CSA Image Header Version ??
0051xx0B SH AcquisitionMatrixText
0051xx0F LO CoilString
0051xx11 LO PATModeText
0051xx13 SH PositivePCSDirections`,"SIEMENS MR VA0  COAD":`0019xx12 DS Magnetic Field Strength
0019xx14 DS ADC Voltage
0019xx16 DS ADC Offset
0019xx20 DS Transmitter Amplitude
0019xx21 IS Number of Transmitter Amplitudes
0019xx22 DS Transmitter Attenuator
0019xx24 DS Transmitter Calibration
0019xx26 DS Transmitter Reference
0019xx50 DS Receiver Total Gain
0019xx51 DS Receiver Amplifier Gain
0019xx52 DS Receiver Preamplifier Gain
0019xx54 DS Receiver Cable Attenuation
0019xx55 DS Receiver Reference Gain
0019xx56 IS Receiver Filter Frequency
0019xx60 DS Reconstruction Scale Factor
0019xx62 DS Reference Scale Factor
0019xx70 DS Phase Gradient Amplitude
0019xx71 DS Readout Gradient Amplitude
0019xx72 DS Selection Gradient Amplitude
0019xx80 DS Gradient Delay Time
0019xx82 DS Total Gradient Delay Time
0019xx90 LO Sensitivity Correction Label
0019xx91 DS Saturation Phase Encoding Vector Coronal Component
0019xx92 DS Saturation Readout Vector Coronal Component
0019xxA0 IS RF Watchdog Mask
0019xxA1 DS EPI Reconstruction Slope
0019xxA2 DS RF Power Error Indicator
0019xxA5 DS Specific Absorption Rate SAR
0019xxA6 DS Specific Energy Dose SED
0019xxB0 UL Adjustment Status Mask
0019xxC1 DS EPI Capacity
0019xxC2 DS EPI Inductance
0019xxC3 IS EPI Switch Configuration Code
0019xxC4 IS EPI Switch Hardware Code
0019xxC5 DS EPI Switch Delay Time
0019xxD1 DS Flow Sensitivity
0019xxD2 CS Calculation Submode
0019xxD3 DS Field of View Ratio
0019xxD4 IS Base Raw Matrix Size
0019xxD5 IS 2D Phase Oversampling Lines
0019xxD6 IS 3D Phase Oversampling Part
0019xxD7 IS Echo Line Position
0019xxD8 IS Echo Column Position
0019xxD9 IS Lines per Segment
0019xxDA CS Phase Coding Direction`,"SIEMENS MR VA0  GEN":`0019xx10 DS Total Measurement Time nominal
0019xx11 DS Total Measurement Time current
0019xx12 DS Start Delay Time
0019xx13 DS Dwell Time
0019xx14 IS Number of Phases
0019xx16 UL Sequence Control Mask
0019xx18 UL Measurement Status Mask
0019xx20 IS Number of Fourier Lines nominal
0019xx21 IS Number of Fourier Lines current
0019xx26 IS Number of Fourier Lines after Zero
0019xx28 IS First Measured Fourier Line
0019xx30 IS Acquisition Columns
0019xx31 IS Reconstruction Columns
0019xx40 IS AC Element Number
0019xx41 UL AC Element Select Mask
0019xx42 UL AC Element Data Mask
0019xx43 IS AC Element To ADC Connect
0019xx44 IS AC Element Noise Level
0019xx45 IS AC ADC Pair Number
0019xx46 UL AC Combination Mask
0019xx50 IS Number of Averages current
0019xx60 DS Flip Angle
0019xx70 IS Number of Prescans
0019xx81 CS Filter Type for Raw Data
0019xx82 DS Filter Parameter for Raw Data
0019xx83 CS Filter Type for Image Data
0019xx84 DS Filter Parameter for Image Data
0019xx85 CS Filter Type for Phase Correction
0019xx86 DS Filter Parameter for Phase Correction
0019xx87 CS Normalization Filter Type for Image Data
0019xx88 DS Normalization Filter Parameter for Image Data
0019xx90 IS Number of Saturation Regions
0019xx91 DS Saturation Phase Encoding Vector Sagittal Compo...
0019xx92 DS Saturation Readout Vector Sagittal Component
0019xx93 IS EPI Stimulation Monitor Mode
0019xx94 DS Image Rotation Angle
0019xx96 UL Coil ID Mask
0019xx97 UL Coil Class Mask
0019xx98 DS Coil Position
0019xxA0 DS EPI Reconstruction Phase
0019xxA1 DS EPI Reconstruction Slope
0021xx20 IS Phase Corrections Rows sequence
0021xx21 IS Phase Corrections Columns sequence
0021xx22 IS Phase Corrections Rows reconstruction
0021xx24 IS Phase Corrections Columns reconstruction
0021xx30 IS Number of 3D Raw Partitions nominal
0021xx31 IS Number of 3D Raw Partitions current
0021xx34 IS Number of 3D Image Partitions
0021xx36 IS Actual 3D Image Partition Number
0021xx39 DS Slab Thickness
0021xx40 IS Number of Slices nominal
0021xx41 IS Number of Slices current
0021xx42 IS Current Slice Number
0021xx43 IS Current Group Number
0021xx44 DS Current Slice Distance Factor
0021xx45 IS MIP Start Row
0021xx46 IS MIP Stop Row
0021xx47 IS MIP Start Column
0021xx48 IS MIP Stop Column
0021xx49 IS MIP Start Slice
0021xx4A IS MIP Stop Slice
0021xx4F CS Order of Slices
0021xx50 UL Signal Mask
0021xx52 IS Delay after Trigger
0021xx53 IS RRInterval
0021xx54 DS Number of Trigger Pulses
0021xx56 DS Repetition Time effective
0021xx57 CS Gate Phase
0021xx58 DS Gate Threshold
0021xx59 DS Gated Ratio
0021xx60 IS Number of Interpolated Images
0021xx70 IS Number of Echoes
0021xx72 DS Second Echo Time
0021xx73 DS Second Repetition Time
0021xx80 IS Cardiac Code
0021xx91 DS Saturation Phase Encoding Vector Transversal Co...
0021xx92 DS Saturation Readout Vector Transversal Component
0021xx93 DS EPI Change Value of Magnitude
0021xx94 DS EPI Change Value of X Component
0021xx95 DS EPI Change Value of Y Component
0021xx96 DS EPI Change Value of Z Component`,"SIEMENS MR VA0  RAW":`0021xx00 CS Sequence Type
0021xx01 IS Vector Size original
0021xx02 IS Vector Size extended
0021xx03 DS Acquired Spectral Range
0021xx04 DS VOI Position
0021xx05 DS VOI Size
0021xx06 IS CSI Matrix Size original
0021xx07 IS CSI Matrix Size extended
0021xx08 DS Spatial Grid Shift
0021xx09 DS Signal Limits Minimum
0021xx10 DS Signal Limits Maximum
0021xx11 DS Spec Info Mask
0021xx12 DS EPI Time Rate of Change of Magnitude
0021xx13 DS EPI Time Rate of Change of X Component
0021xx14 DS EPI Time Rate of Change of Y Component
0021xx15 DS EPI Time Rate of Change of Z Component
0021xx16 DS EPI Time Rate of Change Legal Limit 1
0021xx17 IS EPI Operation Mode Flag
0021xx18 DS EPI Field Calculation Safety Factor
0021xx19 DS EPI Legal Limit 1 of Change Value
0021xx20 DS EPI Legal Limit 2 of Change Value
0021xx21 DS EPI Rise Time
0021xx30 DS AC ADC Offset
0021xx31 DS AC Preamplifier Gain
0021xx50 CS Saturation Type
0021xx51 DS Saturation Normal Vector
0021xx52 DS Saturation Position Vector
0021xx53 DS Saturation Thickness
0021xx54 DS Saturation Width
0021xx55 DS Saturation Distance`,"SIEMENS NUMARIS II":`7FE3xx00 LO Image Graphics Format Code
7FE3xx10 OB Image Graphics
7FE3xx20 OB Image Graphics Dummy`,"SIEMENS RA GEN":`0011xx20 UL Total Fluoro TimePatient
0011xx25 UL Dose Area ProductPatient
0011xx30 LO Patient DOB
0011xx35 LO Patient Initial Puck Counter
0011xx40 CS Patient Initial Position
0019xx15 CS Acquired Plane
0019xx20 UL Scene Flag
0019xx22 UL ReferencePhotofile Flag
0019xx24 LO Scene Name
0019xx26 US Acquisition Index
0019xx28 US Mixed Pulse Mode
0019xx2A US Number of Positions
0019xx2C US Number of Phases
0019xx2E US Framerate for 8 Positions
0019xx30 US FramesPhase
0019xx32 US Stepping Direction
0019xx44 US Image Transfer Delay
0019xx46 UL InversNot Invers
0019xx4C US Blanking Circle Diameter
0019xx50 US Stand Data Valid
0019xx52 US Table Tilt
0019xx54 US Table Axis Rotation
0019xx56 US Table Longitudinal Position
0019xx58 US Table Side Offset
0019xx5A US Table Isocenter Height
0019xx5E UL Collimation Data Valid
0019xx60 UL PERI Sequence Number
0019xx62 UL PERI Total Scenes
0019xx64 US PERI Overlap Top
0019xx66 UL PERI Overlap Bottom
0019xx68 UL Raw Image Number
0019xx6A UL XRay Data Valid
0019xx76 UL Filling Average Factor
0019xx9C UL II Level CalibrationFactor
0019xx9E UL Nativ Review Flag
0021xx15 US Images in Study
0021xx20 US Scenes in Study
0021xx25 US Images in Photofile
0021xx30 US Images in All Scenes`,"SIEMENS RA PLANE A":`0019xx20 UL System Calibration Factor Plane A
0019xx22 US XRay Parameter Set Number
0019xx24 US XRay System
0019xx28 US Acquired Display Mode
0019xx2C US Acquisition Framerate
0019xx2E US Maximum Frame Limit
0019xx30 US Native Filter Type
0019xx32 US Subtracted Filter Type
0019xx34 US Filter Factor Native
0019xx36 US Anatomic Blackground Factor
0019xx38 US Window Upper Limit Native
0019xx3A US Window Lower Limit Native
0019xx3C US Window Brightness Phase 1 Sub
0019xx3E US Window Brightness Phase 2 Sub
0019xx40 US Window Contrast Phase 1 Sub
0019xx42 US Window Contrast Phase 2 Sub
0019xx44 US Filter Factor Subtraction
0019xx46 US Peak Opacified
0019xx48 UL Mask Frame
0019xx4A UL BIH Frame
0019xx4C US Center Beam Angulation CaudCran
0019xx4E US Center Beam Angulation LR Anterior
0019xx50 US Longitudinal Position
0019xx52 US Side Offset
0019xx54 US Isocenter Height
0019xx56 US Image Twist
0019xx58 US SourceImage Distance
0019xx5A US Mechanical Magnet Factor
0019xx5C UL Calibration Flag
0019xx5E UL Calibration Angle CranCaud
0019xx60 UL Calibration Angle RAOLAO
0019xx62 UL Calibration Table to Floor Distance
0019xx64 UL Calibration Isocenter to Floor Distance
0019xx66 UL Calibration Isocenter to Source Distance
0019xx68 UL Calibration Source to II Distance
0019xx6A UL Calibration II Zoom
0019xx6C UL Calibration II Field
0019xx6E UL Calibration Factor
0019xx70 UL Calibration Object to Image Distance
0019xx72 UL Calibration System Factor
0019xx74 UL Calibration System Correction
0019xx76 UL Calibration System II Formats
0019xx78 UL Calibration Gantry Data Valid
0019xx7A US Collimator Square Breadth
0019xx7C US Collimator Square Height
0019xx7E US Collimator Square Diameter
0019xx80 US Collimator Finger Turn Angle
0019xx82 US Collimator Finger Position
0019xx84 US Collimator Diaphragm Turn Angle
0019xx86 US Collimator Diagphragm Position 1
0019xx88 US Collimator Diaphragm Position 2
0019xx8A US Collimator Diaphragm Mode
0019xx8C US Collimator Beam Limit Breadth
0019xx8E US Collimator Beam Limit Height
0019xx90 US Collimator Beam Limit Diameter
0019xx92 US XRay Control Mode
0019xx94 US XRay System
0019xx96 US Focal Spot
0019xx98 US Exposure Control
0019xx9A US XRay Voltage
0019xx9C US XRay Current
0019xx9E UL XRay Current Time Product
0019xxA0 US Pulse Time
0019xxA2 US Scene Time Fluoro Clock
0019xxA4 US Maximum PulseRate
0019xxA6 US Pulses per Scene
0019xxA8 UL Dose Area Product of Scene
0019xxAA US Dose
0019xxAC US Dose Rate`,"SIEMENS RA PLANE B":`0019xx20 UL System Calibration Factor Plane B
0019xx22 US XRay Parameter Set Number
0019xx24 US XRay System
0019xx28 US Acquired Display Mode
0019xx2C US Acquisition Framerate
0019xx2E US Maximum Frame Limit
0019xx30 US Native Filter Type
0019xx32 US Subtracted Filter Type
0019xx34 US Filter Factor Native
0019xx36 US Anatomic Blackground Factor
0019xx38 US Window Upper Limit Native
0019xx3A US Window Lower Limit Native
0019xx3C US Window Brightness Phase 1 Sub
0019xx3E US Window Brightness Phase 2 Sub
0019xx40 US Window Contrast Phase 1 Sub
0019xx42 US Window Contrast Phase 2 Sub
0019xx44 US Filter Factor Subtraction
0019xx46 US Peak Opacified
0019xx48 UL Mask Frame
0019xx4A UL BIH Frame
0019xx4C US Center Beam Angulation CaudCran
0019xx4E US Center Beam Angulation LR Anterior
0019xx50 US Longitudinal Position
0019xx52 US Side Offset
0019xx54 US Isocenter Height
0019xx56 US Image Twist
0019xx58 US SourceImage Distance
0019xx5A US Mechanical Magnet Factor
0019xx5C UL Calibration Flag
0019xx5E UL Calibration Angle CranCaud
0019xx60 UL Calibration Angle RAOLAO
0019xx62 UL Calibration Table to Floor Distance
0019xx64 UL Calibration Isocenter to Floor Distance
0019xx66 UL Calibration Isocenter to Source Distance
0019xx68 UL Calibration Source to II Distance
0019xx6A UL Calibration II Zoom
0019xx6C UL Calibration II Field
0019xx6E UL Calibration Factor
0019xx70 UL Calibration Object to Image Distance
0019xx72 UL Calibration System Factor
0019xx74 UL Calibration System Correction
0019xx76 UL Calibration System II Formats
0019xx78 UL Calibration Gantry Data Valid
0019xx7A US Collimator Square Breadth
0019xx7C US Collimator Square Height
0019xx7E US Collimator Square Diameter
0019xx80 US Collimator Finger Turn Angle
0019xx82 US Collimator Finger Position
0019xx84 US Collimator Diaphragm Turn Angle
0019xx86 US Collimator Diagphragm Position 1
0019xx88 US Collimator Diaphragm Position 2
0019xx8A US Collimator Diaphragm Mode
0019xx8C US Collimator Beam Limit Breadth
0019xx8E US Collimator Beam Limit Height
0019xx90 US Collimator Beam Limit Diameter
0019xx92 US XRay Control Mode
0019xx94 US XRay System
0019xx96 US Focal Spot
0019xx98 US Exposure Control
0019xx9A US XRay Voltage
0019xx9C US XRay Current
0019xx9E UL XRay Current Time Product
0019xxA0 US Pulse Time
0019xxA2 US Scene Time Fluoro Clock
0019xxA4 US Maximum PulseRate
0019xxA6 US Pulses per Scene
0019xxA8 UL Dose Area Product of Scene
0019xxAA US Dose
0019xxAC US Dose Rate`,"SIEMENS RIS":`0011xx10 LO Patient UID
0011xx11 LO Patient ID
0011xx20 DA Patient Registration Date
0011xx21 TM Patient Registration Time
0011xx30 PN Patient NameRIS
0011xx31 PN Patient Prename
0011xx40 LO Patient Hospital Status
0011xx41 LO Medical Alerts
0011xx42 LO Contrast Allergy
0031xx10 LO Request UID
0031xx45 LO Requesting Physician
0031xx50 LO Requested Physician
0033xx10 LO Patient Study UID`,"SIEMENS SMS-AX  ACQ 1.0":`0021xx00 US Acquisition Type
0021xx01 US Acquisition Mode
0021xx02 US Footswitch Index
0021xx03 US Acquisition Room
0021xx04 SL Current Time Product
0021xx05 SL Dose
0021xx06 SL Skin Dose Percent
0021xx07 SL Skin Dose Accumulation
0021xx08 SL Skin Dose Rate
0021xx09 UL Impac Filename
0021xx0A UL Copper Filter
0021xx0B US Measuring Field
0021xx0C SS Post Blanking Circle
0021xx0D SS Dyna Angles
0021xx0E SS Total Steps
0021xx0F SL Dyna X-Ray Info
0021xx10 US Modality LUT Input Gamma
0021xx11 US Modality LUT Output Gamma
0021xx12 OB SH_STPAR
0021xx13 US Acquisition Zoom
0021xx14 SS Dyna Angulation Step Width
0021xx15 US Harmonization
0021xx16 US DR Single Flag
0021xx17 SL Source to Isocenter
0021xx18 US Pressure Data
0021xx19 SL ECG Index Array
0021xx1A US FD Flag
0021xx1B OB SH_ZOOM
0021xx1C OB SH_COLPAR
0021xx1D US K-Factor
0021xx1E US EVE
0021xx1F SL Total Scene Time
0021xx20 US Restore Flag
0021xx21 US Stand Movement Flag
0021xx22 US FD Rows
0021xx23 US FD Columns
0021xx24 US Table Movement Flag
0021xx25 LO Original Organ Program Name
0021xx26 DS Crispy XPI Filter`,"SIEMENS SMS-AX  ORIGINAL IMAGE INFO 1.0":`0025xx00 US View Native
0025xx01 US Original Series Number
0025xx02 US Original Image Number
0025xx03 US Win Center
0025xx04 US Win Width
0025xx05 US Win Brightness
0025xx06 US Win Contrast
0025xx07 US Original Frame Number
0025xx08 US Original Mask Frame Number
0025xx09 US Opac
0025xx0A US Original Number of Frames
0025xx0B DS Original Scene Duration
0025xx0C LO Identifier LOID
0025xx0D SS Original Scene VFR Info
0025xx0E SS Original Frame ECG Position
0025xx0F SS Original ECG 1st Frame Offset (retired)
0025xx10 SS Zoom Flag
0025xx11 US Flex
0025xx12 US Number of Mask Frames
0025xx13 US Number of Fill Frames
0025xx14 IS Series Number
0025xx15 IS Image Number`,"SIEMENS SMS-AX  QUANT 1.0":`0023xx00 DS Horizontal Calibration Pixel Size
0023xx01 DS Vertical Calibration Pixel Size
0023xx02 LO Calibration Object
0023xx03 DS Calibration Object Size
0023xx04 LO Calibration Method
0023xx05 ST Filename
0023xx06 IS Frame Number
0023xx07 IS Calibration Factor Multiplicity
0023xx08 IS Calibration TOD Value`,"SIEMENS SMS-AX  VIEW 1.0":`0019xx00 US Review Mode
0019xx01 US Anatomical Background Percent
0019xx02 US Number of Phases
0019xx03 US Apply Anatomical Background
0019xx04 SS Pixel Shift Array
0019xx05 US Brightness
0019xx06 US Contrast
0019xx07 US Enabled
0019xx08 US Native Edge Enh. Percent Gain
0019xx09 SS Native Edge Enh. LUT Index
0019xx0A SS Native Edge Enh. Kernel Size
0019xx0B US Subtr. Edge Enh. Percent Gain
0019xx0C SS Subtr. Edge Enh. LUT Index
0019xx0D SS Subtr. Edge Enh. Kernel Size
0019xx0E US Fade Percent
0019xx0F US Flipped Before Laterality Applied
0019xx10 US Apply Fade
0019xx11 US RefImages Taken
0019xx12 US Zoom
0019xx13 SS Pan X
0019xx14 SS Pan Y
0019xx15 SS Native Edge Enh. Adv Perc. Gain
0019xx16 SS Subtr. Edge Enh. Adv Perc. Gain
0019xx17 US Invert Flag
0019xx1A OB Quant 1K Overlay
0019xx1B US Original Resolution
0019xx1C DS Auto Window Center
0019xx1D DS Auto Window Width`,SIEMENS_FLCOMPACT_VA01A_PROC:`0017xx0A SS Internal Data
0017xx0B SS Internal Data
0017xx0C SS Internal Data
0017xx0D FL Internal Data
0017xx0E LO Internal Data
0017xx0F LO Internal Data
0017xx14 US Internal Data
0017xx16 US Internal Data
0017xx17 US Internal Data
0017xx18 US Internal Data
0017xx19 US Internal Data
0017xx1A US Internal Data
0017xx1B US Internal Data
0017xx1C US Internal Data
0017xx1E US Internal Data
0017xx1F SS Internal Data
0017xx20 SS Internal Data
0017xx21 US Internal Data
0017xx22 US Internal Data
0017xx23 US Internal Data
0017xx24 US Internal Data
0017xx25 US Internal Data
0017xx26 US Internal Data
0017xx27 US Internal Data
0017xx28 FL Internal Data
0017xx29 FL Internal Data
0017xx48 SS Internal Data
0017xx49 SS Internal Data
0017xx4A SS Internal Data
0017xx4B SS Internal Data
0017xx4C LO Internal Data
0017xx4D SS Internal Data
0017xx4E LO Internal Data
0017xx4F LO Internal Data
0017xx50 SS Internal Data
0017xx51 FL Internal Data
0017xx52 SS Internal Data
0017xx53 SS Internal Data
0017xx54 SS Internal Data
0017xx55 SS Internal Data
0017xx5A OW Internal Data
0017xx5B OW Internal Data
0017xx5C OW Internal Data
0017xx64 US Internal Data
0017xx66 US Internal Data
0017xx67 US Internal Data
0017xx68 US Internal Data
0017xx85 US Internal Data
0017xx86 US Internal Data
0017xx87 US Internal Data
0017xx88 US Internal Data
0017xx89 US Internal Data
0017xx8A US Internal Data
0017xx8B US Internal Data
0017xx8C FL Internal Data
0017xx8D FL Internal Data
0017xx8E US Internal Data
0017xx8F US Internal Data
0017xxA0 US Internal Data
0017xxA1 US Internal Data
0017xxA2 US Internal Data
0017xxA3 US Internal Data
0017xxA4 US Internal Data
0017xxA5 US Internal Data
0017xxA6 US Internal Data
0017xxB0 DS Internal Data
0017xxC0 LO Internal Data`,"Siemens: Thorax/Multix FD Lab Settings":`0019xx00 LT Internal Value
0019xx02 LO Total Area Dose Product
0019xx05 US Cassette Image
0019xx06 FD Table Object Distance
0019xx07 FD Table Detector Distance
0019xx08 US Ortho Step Distance
0021xx08 US Auto Window Flag
0021xx09 SL Auto Window Center
0021xx0A SL Auto Window Width
0021xx0B SS Filter ID
0021xx14 US Anatomic Correct View
0021xx15 SS Auto Window Shift
0021xx16 DS Auto Window Expansion
0021xx17 LO System Type
0021xx30 SH Anatomic Sort Number
0021xx31 SH Acquisition Sort Number`,"Siemens: Thorax/Multix FD Post Processing":`0021xx00 US Label Left
0021xx01 SS Label Left Orientation
0021xx02 FL Label Left Percentage X
0021xx03 FL Label Left Percentage X
0021xx04 US Label Right
0021xx05 SS Label Right Orientation
0021xx06 FL Label Right Percentage X
0021xx07 FL Label Right Percentage X
0021xx08 US Auto Window Flag
0021xx09 SL Auto Window Center
0021xx0A SL Auto Window Width
0021xx0B SS Filter ID
0021xx0C FL Degree of Edge Enhancement
0021xx0D SS Half Kernel Size
0021xx0E US Dose Control Value
0021xx0F US Deleted Image Flag
0021xx10 US Same Size Support
0021xx11 SS Label Left Init Position
0021xx12 SS Label Right Init Position
0021xx13 SS Patient Rotation
0021xx14 US Anatomic Correct View Flag
0021xx15 SS Auto Window Shift
0021xx16 DS Auto Window Expansion`,"Siemens: Thorax/Multix FD Raw Image Settings":`0025xx00 SS Raw Image Amplification
0025xx01 SS Gamma LUT
0025xx02 US Collimator Manual
0025xx03 FL Collimator Up Left X Percentage
0025xx04 FL Collimator Up Right X Percentage
0025xx05 FL Collimator Low Left X Percentage
0025xx06 FL Collimator Low Right X Percentage
0025xx07 FL Collimator Up Left Y Percentage
0025xx08 FL Collimator Up Right Y Percentage
0025xx09 FL Collimator Low Left Y Percentage
0025xx0A FL Collimator Low Right Y Percentage
0025xx0B US Set Gray
0025xx0C SS Harmonization Kernel
0025xx0D FL Harmonization Gain
0025xx0E SS Edge Enhancement Kernel
0025xx0F FL Edge Enhancement Gain
0025xx10 LT Raw Image File Name
0025xx11 SS Global Offset
0025xx12 SS Image Columns
0025xx13 SS Image Rows
0025xx14 SS Image Alignment
0025xx15 SS Active Image Columns
0025xx16 SS Active Image Rows
0025xx17 LO System Type
0025xx18 US Auto Gain
0025xx19 US Ortho Sub Sampling
0025xx1A US Image Crop Upper Left
0025xx1B US Image Crop Upper Right
0025xx1C US Image Crop Lower Left
0025xx1D US Image Crop Lower Right
0025xx30 US Manual Cropping
0025xx31 SS Gamma LUT Parameter 1
0025xx32 DS Gamma LUT Parameter 2
0025xx33 SS Gamma LUT Parameter 3
0025xx34 SS Gamma LUT Parameter 4`,"Siemens: Thorax/Multix FD Version":`0017xx00 LO Build Date
0017xx01 LO IOD Version`,SIENET:`0009xx01 US SIENET Command Field
0009xx14 LO Receiver PLA
0009xx16 US Transfer Priority
0009xx29 LO Actual User
0091xx20 PN Patient Name
0095xx01 LO Examination Folder ID
0095xx04 SL Folder Reported Status
0095xx05 LO Folder Reporting Radiologist
0095xx07 LO SIENET ISA PLA
0095xx0C SL Folder Rebuild Status
0099xx02 UL Key Images
0099xx05 SL Image Number`,"Silhouette Annot V1.0":`0029xx11 IS Annotation Name
0029xx12 LT Annotation Font
0029xx13 LT Annotation Text Foreground Color
0029xx14 LT Annotation Text Background Color
0029xx15 UL Annotation Text Backing Mode
0029xx16 UL Annotation Text Justification
0029xx17 UL Annotation Text Location
0029xx18 LT Annotation Text String
0029xx19 UL Annotation Text Attach Mode
0029xx20 UL Annotation Text Cursor Mode
0029xx21 UL Annotation Text Shadow Offset X
0029xx22 UL Annotation Text Shadow Offset Y
0029xx23 LT Annotation Line Color
0029xx24 UL Annotation Line Thickness
0029xx25 UL Annotation Line Type
0029xx26 UL Annotation Line Style
0029xx27 UL Annotation Line Dash Length
0029xx28 UL Annotation Line Attach Mode
0029xx29 UL Annotation Line Point Count
0029xx30 FD Annotation Line Points
0029xx31 UL Annotation Line Control Size
0029xx32 LT Annotation Marker Color
0029xx33 UL Annotation Marker Type
0029xx34 UL Annotation Marker Size
0029xx35 FD Annotation Marker Location
0029xx36 UL Annotation Marker Attach Mode
0029xx37 LT Annotation Geom Color
0029xx38 UL Annotation Geom Thickness
0029xx39 UL Annotation Geom Line Style
0029xx40 UL Annotation Geom Dash Length
0029xx41 UL Annotation Geom Fill Pattern
0029xx42 UL Annotation Interactivity
0029xx43 FD Annotation Arrow Length
0029xx44 FD Annotation Arrow Angle
0029xx45 UL Annotation Don't Save`,"Silhouette Line V1.0":`0029xx11 IS Line Name
0029xx12 LT Line Name Font
0029xx13 UL Line Name Display
0029xx14 LT Line Normal Color
0029xx15 UL Line Type
0029xx16 UL Line Thickness
0029xx17 UL Line Style
0029xx18 UL Line Dash Length
0029xx19 UL Line Interactivity
0029xx20 LT Line Measurement Color
0029xx21 LT Line Measurement Font
0029xx22 UL Line Measurement Dash Length
0029xx23 UL Line Point Space
0029xx24 FD Line Points
0029xx25 UL Line Control Point Size
0029xx26 UL Line Control Point Space
0029xx27 FD Line Control Points
0029xx28 LT Line Label
0029xx29 UL Line Don't Save`,"Silhouette ROI V1.0":`0029xx11 IS ROI Name
0029xx12 LT ROI Name Font
0029xx13 LT ROI Normal Color
0029xx14 UL ROI Fill Pattern
0029xx15 UL ROI Bp Seg
0029xx16 UN ROI Bp Seg Pairs
0029xx17 UL ROI Seed Space
0029xx18 UN ROI Seeds
0029xx19 UL ROI Line Thickness
0029xx20 UL ROI Line Style
0029xx21 UL ROI Line Dash Length
0029xx22 UL ROI Interactivity
0029xx23 UL ROI Name Position
0029xx24 UL ROI Name Display
0029xx25 LT ROI Label
0029xx26 UL ROI Shape
0029xx27 FD ROI Shape Tilt
0029xx28 UL ROI Shape Points Count
0029xx29 UL ROI Shape Points Space
0029xx30 FD ROI Shape Points
0029xx31 UL ROI Shape Control Points Count
0029xx32 UL ROI Shape Control Points Space
0029xx33 FD ROI Shape Control Points
0029xx34 UL ROI Don't Save`,"Sound Technologies":`F001xx00 CS Patient Species
F001xx01 CS Patient Breed
F001xx02 CS Patient Category Size
F001xx03 CS Patient Sex Extended (including spay/neuter)
F001xx04 CS Image View
F001xx05 CS Anatomy Imaged
F001xx06 CS Image enhancements
F001xx07 CS Detector Settings
F001xx08 CS Application Version
F001xx09 LO Image Laterality Extended
F001xx0A PN Client Name
F001xx0B UI Reference Study Instance Uid
F001xx0C UI Reference Series Instance Uid
F001xx0D LO Exam Ref Id
F001xx0E ST Physician Of Record Address
F001xx0F SH Physician Of Record Phone Numbers
F001xx10 LT Reason For Study
F001xx11 LO Protocol
F001xx12 LO CaptureInputType
F001xx13 LT Exam Complaint
F001xx14 LO Exam Web Code
F001xx15 LO Exam Category
F001xx16 SH Exam Diagnosis
F001xx17 PN Exam Created By
F001xx18 LO Exam Created By Group
F001xx19 DT Exam Required By DateTime
F001xx1A LO Capture Type
F001xx1B IS Telemed Exam ID
F001xx1C LO Exam Created By Guid
F001xx1D LO Client Name Guid`,SPI:`0009xx10 LO Comments
0009xx15 LO Unique Identifier
0009xx40 US Data Object Type
0009xx41 SH Data Object Subtype
0011xx10 LO Organ
0011xx15 LO Allergy Indication
0011xx20 CS Pregnancy
0029xx60 LO Compression Algorithm`,"SPI Release 1":`0009xx10 LO Comments
0009xx15 LO UID
0009xx40 US Data Object Type
0009xx41 SH Data Object Subtype
0011xx10 LO Organ
0011xx15 LO Allergy Indication
0011xx20 LO Pregnancy
0029xx60 LO Compression Algorithm`,"SPI RELEASE 1":`0009xx10 LO Comments
0009xx15 LO Unique Identifier
0009xx40 US Data Object Type
0009xx41 SH Data Object Subtype
0011xx10 LO Organ
0011xx15 LO Allergy Indication
0011xx20 CS Pregnancy
0029xx60 LO Compression Algorithm`,"SPI-P Release 1":`0009xx00 LT Data Object Recognition Code
0009xx04 LO Image Data Consistency
0009xx15 LO Unique Identifier
0009xx31 LO PACS Unique Identifier
0009xx34 LO Cluster Unique Identifier
0009xx38 LO System Unique Identifier
0009xx51 LO Study Unique Identifier
0009xx61 LO Series Unique Identifier
0011xx10 LT Patient Entry ID
0019xx10 US Mains Frequency
0019xx25 LO Original Pixel Data Quality
0019xx30 US ECG Triggering
0019xx31 UN ECG 1 Offset
0019xx32 UN ECG 2 Offset 1
0019xx33 UN ECG 2 Offset 2
0019xx50 US Video Scan Mode
0019xx51 US Video LineRate
0019xx60 US Xray Technique
0019xx61 DS Image Identifier Format
0019xx62 US Iris Diaphragm
0019xx63 CS Filter
0019xx64 CS Cine Parallel
0019xx65 CS Cine Master
0019xx70 US Exposure Channel
0019xx71 UN Exposure Channel First Image
0019xx72 US Processing Channel
0019xx80 DS Acquisition Delay
0019xx81 UN Relative Image Time
0019xx90 CS Video White Compression
0019xxA0 US Angulation
0019xxA1 US Rotation
0021xx12 LT Series Unique Identifier
0029xx20 DS Pixel Aspect Ratio
0029xx25 LO Processed Pixel Data Quality
0029xx70 LT Window ID
0029xx71 CS Video Invert Subtracted
0029xx72 CS Video Invert Nonsubtracted
0029xx77 CS Window Select Status
0029xx78 LT ECG Display Printing ID
0029xx79 CS ECG Display Printing
0029xx7E CS ECG Display Printing Enable Status
0029xx7F CS ECG Display Printing Select Status
0029xx80 LT Physiological Display ID
0029xx81 US Preferred Physiological Channel Display
0029xx8E CS Physiological Display Enable Status
0029xx8F CS Physiological Display Select Status
0029xxC0 LT Functional Shutter ID
0029xxC1 US Field Of Shutter
0029xxC5 LT Field Of Shutter Rectangle
0029xxCE CS Shutter Enable Status
0029xxCF CS Shutter Select Status
7FE1xx10 UN Pixel Data`,"SPI-P Release 1;1":`0019xx00 UN Physiological Data Type
0019xx01 UN Physiological Data Channel And Kind
0019xx02 US Sample Bits Allocated
0019xx03 US Sample Bits Stored
0019xx04 US Sample High Bit
0019xx05 US Sample Representation
0019xx06 UN Smallest Sample Value
0019xx07 UN Largest Sample Value
0019xx08 UN Number Of Samples
0019xx09 UN Sample Data
0019xx0A UN Sample Rate
0019xx10 UN Physiological Data Type 2
0019xx11 UN Physiological Data Channel And Kind 2
0019xx12 US Sample Bits Allocated 2
0019xx13 US Sample Bits Stored 2
0019xx14 US Sample High Bit 2
0019xx15 US Sample Representation 2
0019xx16 UN Smallest Sample Value 2
0019xx17 UN Largest Sample Value 2
0019xx18 UN Number Of Samples 2
0019xx19 UN Sample Data 2
0019xx1A UN Sample Rate 2
0029xx00 LT Zoom ID
0029xx01 DS Zoom Rectangle
0029xx03 DS Zoom Factor
0029xx04 US Zoom Function
0029xx0E CS Zoom Enable Status
0029xx0F CS Zoom Select Status
0029xx40 LT Magnifying Glass ID
0029xx41 DS Magnifying Glass Rectangle
0029xx43 DS Magnifying Glass Factor
0029xx44 US Magnifying Glass Function
0029xx4E CS Magnifying Glass Enable Status
0029xx4F CS Magnifying Glass Select Status`,"SPI-P Release 1;2":`0029xx00 LT Subtraction Mask ID
0029xx04 UN Masking Function
0029xx0C UN Proprietary Masking Parameters
0029xx1E CS Subtraction Mask Enable Status
0029xx1F CS Subtraction Mask Select Status`,"SPI-P Release 1;3":`0029xx00 LT Image Enhancement ID
0029xx01 LT Image Enhancement
0029xx02 LT Convolution ID
0029xx03 LT Convolution Type
0029xx04 LT Convolution Kernel Size ID
0029xx05 US Convolution Kernel Size
0029xx06 US Convolution Kernel
0029xx0C DS Enhancement Gain
0029xx1E CS Image Enhancement Enable Status
0029xx1F CS Image Enhancement Select Status`,"SPI-P-PCR Release 2":`0019xx10 US Reader Mode
0019xx20 ST MRM Code
0019xx40 DS Latitude
0019xx60 ST View Name`,"SPI-P-Private-CWS Release 1":`0021xx00 LT Window Of Images ID
0021xx01 CS Window Of Images Type
0021xx02 IS WindowOfImagesScope`,"SPI-P-Private-DiDi Release 1":`0019xx00 LT Post Mode String
0019xx01 LT Post Data
0019xx10 LT Image Header
0019xx20 LT SCPreName
0019xx21 IS SCPostNo
0019xx22 LT SCSOPInstanceUID
0019xx23 LT SCCreationDate
0019xx24 LT SCProcessingCategory
0019xx25 LT SCPostMethod
0019xx26 LT SCPostString
0019xx27 LT SCPostString2
0019xx28 LT SCMode
0019xx29 IS SCStCommit
0019xx2A IS SCExported
0019xx2B IS SCPrinted
0019xx2C LT SCOperator
0019xx40 LT SCPreName
0019xx41 IS SCPreType`,"SPI-P-XSB-DCI Release 1":`0019xx10 LT Video Beam Boost
0019xx11 US Channel Generating Video Sync
0019xx12 US Video Gain
0019xx13 US Video Offset
0019xx20 DS RTD Data Compression Factor`,STENTOR:`0073xx02 LT Private Creator
0073xx03 UT Stentor Remote AETitle Element
0073xx04 UT Stentor Local AETitle Element
0073xx06 UT Stentor Transfer Syntax Value`,SVISION:`0017xx00 LO Extended Body Part
0017xx10 LO Extended View Position
0017xx20 SQ Scheduled Procedure Step
0017xxA0 IS Fixed Grid System
0017xxF0 IS Images SOP Class
0019xx00 IS AEC Field
0019xx01 IS AEC Film Screen
0019xx02 IS AEC Density
0019xx10 IS Patient Thickness
0019xx18 IS Beam Distance
0019xx20 IS Workstation Number
0019xx28 IS Tube Number
0019xx30 IS Bucky Grid
0019xx34 IS Focus
0019xx38 IS Age Group
0019xx40 IS Collimator Distance X
0019xx41 IS Collimator Distance Y
0019xx50 IS Bucky Height
0019xx60 IS Bucky Angle
0019xx68 IS C-Arm Angle
0019xx69 IS Collimator Angle
0019xx70 IS Filter Number
0019xx74 LO Filter Material 1
0019xx75 LO Filter Material 2
0019xx78 DS Filter Thickness 1
0019xx79 DS Filter Thickness 2
0019xx80 IS Bucky Format
0019xx81 IS Object Position
0019xx90 LO Desk Command
0019xx91 IS Central Beam X
0019xx92 IS Central Beam Y
0019xx93 IS Tube Turn Angle
0019xx94 IS Stand drive level
0019xxA0 DS Extended Exposure Time
0019xxA1 DS Actual Exposure Time
0019xxA8 DS Extended X-ray Tube Current
0019xxB0 IS Dose Indicator
0019xxB1 IS Shift Reference Value
0021xx00 DS Noise Reduction
0021xx01 DS Contrast Amplification
0021xx02 DS Edge Contrast Boosting
0021xx03 DS Latitude Reduction
0021xx10 LO Find Range Algorithm
0021xx11 DS Threshold C-Algorithm
0021xx20 LO Sensometric Curve
0021xx30 DS Lower Window Offset
0021xx31 DS Upper Window Offset
0021xx40 DS Min. Printable Density
0021xx41 DS Max. Printable Density
0021xx50 DS Min. Window Latitude
0021xx51 DS Max. Window Latitude
0021xx52 DS Rel. Window Alignment
0021xx60 DS Decomposition Layer
0021xx90 DS Brightness
0021xx91 DS Contrast
0021xx92 DS Shape Factor
0023xx00 LO Image Laterality
0023xx01 IS Letter Position
0023xx02 IS Burned In Annotation
0023xxF0 IS Image SOP Class
0025xx00 IS Original Image
0025xx01 IS Not Processed Image
0025xx02 IS Cut Out Image
0025xx03 IS Duplicated Image
0025xx04 IS Stored Image
0025xx05 IS Retrieved Image
0025xx06 IS New Image
0025xx07 IS Media Stored Image
0025xx08 IS Image State
0025xx09 IS Image Stitched Manually
0025xx0A IS Image Stitched Automatically
0025xx20 LO Source Image File
0025xx21 LO Source UID
0027xx00 IS Number of Series
0027xx01 IS Number of Studies
0027xx10 DT Oldest Series
0027xx11 DT Newest Series
0027xx12 DT Oldest Study
0027xx13 DT Newest Study
0029xx00 IS Key Note Instance UID
0029xx01 IS Storage State
0029xx02 IS Referenced Image SOP Class
0029xx03 LO Ref. Image Instance UID
0029xx04 IS Rel. Presentation State Number
0029xx05 LO Rel. Presentation State UID`,"TOSHIBA COMAPL HEADER":`0029xx08 CS COMAPL Header Type
0029xx09 LO COMAPL Header Version
0029xx20 OB COMAPL History Information`,"TOSHIBA COMAPL OOG":`0029xx08 CS COMAPL OOG Type
0029xx09 LO COMAPL OOG Version`,"TOSHIBA ENCRYPTED SR DATA":"7015xx00 OB Toshiba US Private Data","TOSHIBA MDW HEADER":`0029xx08 CS Application Header Type
0029xx09 LO Application Header Version
0029xx10 CS Image Header Type
0029xx11 LO Image Header Version
0029xx12 OB Image Header Info
0029xx18 CS Series Header Type
0029xx19 LO Series Header Version
0029xx20 OB Series Header Info
0029xx31 LO PMTF Information 1
0029xx32 UL PMTF Information 2
0029xx33 UL PMTF Information 3
0029xx34 CS PMTF Information 4`,"TOSHIBA MDW NON-IMAGE":`0029xx08 CS Application Header Type
0029xx09 LO Application Header Version
0029xx10 OB Application Header Data
0029xx20 OB Application Header Data
7FE1xx10 OB Toshiba US Private Data`,"TOSHIBA_MEC_CT_1.0":`0019xx08 LT Orientation Head Feet
0019xx09 LT View Direction
0019xx0A LT Orientation Supine Prone
0019xx0B DS Location
0019xx0C CS Scan View Direction
0019xx0D TM Time`,TOSHIBA_MEC_CT3:`7005xx00 OB CT Private Data 1
7005xx03 SH Cardiac R-R Mean Time
7005xx04 SH Cardiac Reconstruction Gating Phase in Percent
7005xx05 SH Cardiac Reconstruction Gating Phase in ms
7005xx06 SH Cardiac Reconstruction Mode
7005xx07 DS Reconstruction Center
7005xx08 DS Detector Slice Thickness in mm
7005xx09 LO Number of Detector rows to Reconstruct
7005xx0A DS Table Speed in mm/rot
7005xx0B SH Filter
7005xx0C SH Reconstruction Correction Type
7005xx0D CS Organ
7005xx0E SH File Type Remarks
7005xx0F SH Direction
7005xx10 OB CT Private Data 2
7005xx11 LT Series Comment
7005xx12 SH Position
7005xx13 US Expert Plan No.
7005xx14 US Reconstruction ROI No.
7005xx15 US Special Helical ACQ No.
7005xx16 UI Volume UID
7005xx17 US Total Frame Count in the Volume
7005xx18 US Frame No.
7005xx19 UL Frame Sort Key
7005xx1A US Frame Sort Order
7005xx1B SH Convolution Kernel
7005xx1C LO Contrast/Bolus Agent
7005xx1D UL Reconstruction Number
7005xx1E UL Raw Data Number
7005xx1F LO Volume Number
7005xx20 UL Local Series Number
7005xx21 LO Decrease in Artifact Filter
7005xx22 DS Reconstruction Interval
7005xx23 DS Pitch Factor
7005xx24 DA The Acquisition Date of NRA
7005xx25 UL Large Data File Attribute
7005xx26 CS Large Data File Name
7005xx28 SQ Enhanced CT Private Sequence
7005xx29 UI Frame UID
7005xx30 CS Main Modality in Study
7005xx35 DS Scan Range
7005xx36 OB CT Private Data 3
7005xx37 IS Total Frames
7005xx38 IS Start Frame
7005xx39 IS End Frame
7005xx40 FD DLP Dose Length Product
7005xx41 SH Raw Slice Information
7005xx42 US Local Frame No
7005xx43 DS Volume Vector
7005xx44 US Volume Type
7005xx45 DS Relative Table Position of 4D Volume
7005xx46 DS Absolute Table Position of 4D Volume
7005xx47 DS Slice Pitch of 4D Volume
7005xx48 LO Respiratory Gating Inf.
7005xx49 SH Respiration Phase
7005xxF1 CS Protect Mark for Image, Curve or Private Record
7005xxF2 CS Protect Mark for Series Record
7005xxF3 CS Protect Mark for Study Record`,TOSHIBA_MEC_MR3:`700Dxx00 DS Scale Factor
700Dxx01 OB Acquisition Order
700Dxx02 DS Orientation Vector
700Dxx03 SS Flip Flag
700Dxx04 OB Rotate Information
700Dxx05 DS FOV
700Dxx06 US Image Matrix
700Dxx07 OB Image Information
700Dxx08 OB Original Data
700Dxx09 SS Original Data Flag
700Dxx0C CS Receiver Gain Correction Check Flag
700Dxx20 SH Identification Flag of 3D GDC
700Dxx80 US Number of PAC channel
700Dxx81 US Reference mode
700Dxx82 SQ Gain value group for MRS
700Dxx83 FL Gain value of each channel for MRS
700Dxx84 FL Phase value of each channel for MRS
700Dxx85 FL Reference gain value of each channel for MRS
700Dxx86 FL Reference gain value of each channel for MRS
700Dxx87 FL Receiver gain of reference scan
700Dxx88 UL Flag of water Sat pulse
700Dxx89 FL Selected contrast TE
700Dxx8A SQ Raw Data Set Sequence
700Dxx8B DS Multi Slice number
700Dxx8C DS Multi Coverage number
700Dxx8D SQ Raw Data Sequence
700Dxx8E DS Coil Channel No.
700Dxx8F OB MRS Raw Data
700Dxx90 OF MRS Ref Raw Data
700Dxx91 FL Receiver gain of prescan`,"TOSHIBA_MEC_MR3^10":`700D0010 DS 2nd Flip Angle [degree]
700D0011 US Acquisition Inner Matrix
700D0012 US MP2RAGE Flag
700D0013 FL Inversion efficiency of inversion recovery pulse
700D0014 SL Number of dummy shot
700D0015 FL FFE total repetition time[s]
700D0016 LO PAS Name
700D0017 LT Intended Processing
700D0018 SS Scanned Orientation IDs
700D0019 OB PAS Reproduct Information`,TOSHIBA_MEC_OT3:`0009xx00 LO HIS/RIS Study ID
7019xx71 CS Indicator of creator
7019xx72 LO ID of quality assurance reviewer
7019xx73 PN Name of quality assurance reviewer
7019xx74 DA Date of completion of quality assurance
7019xx75 TM Time of completion of quality assurance
7019xx76 LO Host name of quality assurance station
7019xx77 CS Station name and version of quality assurance station
7019xx78 CS Flag of completion of quality assurance
7019xx79 CS Status of quality assurance review
7019xx7A UI Original SOP Instance UID
7019xx7B UI Original Series Instance UID
7019xx7C UI Original Study Instance UID
7019xx7D US Rotation information for image display from original image
7019xx7E SQ Sequence of LR mark
7019xx7F US Rotation status at creation of LR mark
7019xx80 OB_OW Original image data on area of original LR mark
7019xx81 SS X start position of LR mark
7019xx82 SS Y start position of LR mark
7019xx83 US Size of LR mark in X direction
7019xx84 US Size of LR mark in Y direction
7019xx85 LO Previous Patient ID
7019xx86 CS Previous modality`,V1:`0011xx01 OB User Data
0011xx02 DS Normalization Coefficient
0011xx03 DS Receiving Gain
0011xx04 DS Mean Image Noise`,"Varian Medical Systems VISION 3253":`3253xx00 UN XML stream.
3253xx01 UN Data length of the XML stream
3253xx02 UN Extended Interface Format tag`,"VEPRO BROKER 1.0":"0057xx10 SQ VEPRO Data replace sequence","VEPRO BROKER 1.0 DATA REPLACE":`0057xx20 SQ Original data sequence
0057xx30 SQ Replaced data sequence
0057xx40 DA Date of data replacement
0057xx41 TM Time of data replacement
0057xx42 LO Dicom receive node
0057xx43 LO Application name
0057xx44 LO Computer name`,"VEPRO DICOM RECEIVE DATA 1.0":`0059xx40 DA Receive date
0059xx41 TM Receive time
0059xx42 ST Receive node
0059xx43 ST Receive application
0059xx50 ST Receive local computer
0059xx51 ST Receive local ae title
0059xx60 ST Receive remote computer
0059xx61 ST Receive remote ae title
0059xx70 UI Receive original transfer syntax`,"VEPRO DICOM TRANSFER 1.0":"0059xx10 SQ Dicom Transfer Info","VEPRO VIF 3.0 DATA":`0055xx30 OB Icon data
0055xx65 OB Image hash value`,"VEPRO VIM 5.0 DATA":`0055xx10 OB VIFHEADER2
0055xx20 OB VIMDATA2
0055xx30 OB ICONDATA2
0055xx51 UI VEPRO UID ??
0055xx65 OB ??`,"Vital Images SW 3.4":`5653xx10 OB Saved Workflow
5653xx11 LO Saved Workflow File Name
5653xx12 OB Saved Workflow File Data
5653xx13 SL Saved Workflow File Length
5653xx14 SQ Saved Workflow File Sequence
5653xx15 SQ Image Sequence
5653xx16 SL Volume Interpolated Slices
5653xx17 UI Volume SOP Instance UID
5653xx18 SH Saved Workflow Mark`,"Voxar 2.16.124.113543.6003.1999.12.20.12.5.0":`1135xx00 UI Private Voxar Capture UID
1135xx01 OB Private Voxar Saved State
1135xx02 SQ Private Voxar Icon Image Sequence
1135xx03 ST Private Voxar Top Right Display Demographics
1135xx04 ST Private Voxar Bottom Left Display Demographics
1135xx05 IS Private Voxar Span State Schema
1135xx06 UL Private Voxar Live Image Restored Size
1135xx07 UI Private Voxar CaptureType
1135xx08 SQ Private Voxar Capture Source Series UID Sequence
1135xx09 UI Private Voxar Capture Source Series UID
1135xx10 IS Private Voxar Background Gray For Capture
1135xx11 IS Private Voxar Calcium Scoring Report Schema
1135xx12 IS Private Voxar Source Series Number
1135xx13 LO Private Voxar Bottom Left Display Demographics`,"WG12 Supplement 43":`0009xx01 SQ Event Timer Sequence
0009xx02 FD Event Time Interval
0009xx03 SQ Event Code Sequence
0019xx01 FD Focus Depth(s)
0019xx03 SQ Excluded Intervals Sequence
0019xx04 DT Exclusion Start Datetime
0019xx05 FD Exclusion Duration
0019xx06 SQ US Image Description Sequence
0019xx07 SQ Image Data Type Sequence
0019xx08 CS Data Type
0019xx09 SQ Transducer Scan Geometry Code Sequence
0019xx0B CS Aliased Data Type
0019xx0C CS Position Measuring Device Used
0019xx0D SQ Transducer Scanning Configuration Code Sequence
0019xx0E SQ Transducer Beam Steering Code Sequence
0019xx0F SQ Transducer Access Code Sequence
0021xx01 FD Image Position (Volume)
0021xx02 FD Image Orientation (Volume)
0021xx07 CS Ultrasound Acquisition Geometry
0021xx08 FD Apex Position
0021xx09 FD Volume to Transducer Mapping Matrix
0021xx0A FD Volume to Table Mapping Matrix
0021xx0C CS Patient Frame of Reference Source
0021xx0D FD Temporal Position Time Offset
0021xx0E SQ Plane Position (Volume) Sequence
0021xx0F SQ Plane Orientation (Volume) Sequence
0021xx10 SQ Temporal Position Sequence
0021xx11 CS Dimension Organization Type
0029xx01 SQ Data Frame Assignment Sequence
0029xx02 CS Data Path Assignment
0029xx03 US Bits Mapped to Color Lookup Table
0029xx04 SQ Opacity 1 LUT Sequence
0029xx05 CS Opacity 1 LUT Transfer Function
0029xx06 FD Opacity Constant
0029xx07 US Opacity Lookup Table Descriptor
0029xx08 OW Opacity Lookup Table Data
0029xx0B SQ Enhanced Palette Color Lookup Table Sequence
0029xx0C SQ Opacity 2 LUT Sequence
0029xx0D CS Opacity 2 LUT Transfer Function
0029xx0E CS Data Path ID
0029xx0F CS RGB LUT Transfer Function
0029xx10 CS Alpha LUT Transfer Function
0041xx01 CS Performed Protocol Type`};var Xn=new Map,_e=null;function Yn(e){return e.trim().replace(/\s+/g," ").toUpperCase()}function Z0(e){if(!_e){_e=new Map;for(let n of Object.keys(mn))_e.set(Yn(n),n)}return _e.get(Yn(e))}function J0(e){let n=Z0(e);if(!n)return null;let t=Xn.get(n);if(t===void 0){t=new Map;for(let a of mn[n].split(`
`)){let x=a.indexOf(" "),i=a.indexOf(" ",x+1),u=a.slice(x+1,i);t.set(a.slice(0,x),{name:a.slice(i+1),vr:u==="--"?"":u})}Xn.set(n,t)}return t}function Kn(e,n,t){if(!e)return;let a=J0(e);if(a)return a.get(`${n}${t}`)??a.get(`${n}${t.slice(0,2)}xx`)??a.get(`${n}xx${t.slice(2)}`)}var Zn={"ELSCINT1|07A1|42":"Assigned doctor","ELSCINT1|07A1|7B":"Annotation label","ELSCINT1|07A1|A7":"Referred by","ELSCINT1|07A1|D0":"Bulk ID","ELSCINT1|07A3|18":"Study reason","ELSCINT1|07A3|1B":"Reading physician","ELSCINT1|07A3|1C":"Physician name","ELSCINT1|07A3|1D":"Physician initials","ELSCINT1|07A3|1E":"Physician ID","ELSCINT1|07A3|61":"Annotations","ELSCINT1|07A5|40":"Report composed by"};function Jn(e,n){return Zn[`${e}|${n.group}|${n.element.slice(2)}`]??""}var et=/\b(patient|doctor|physician|referr(?:ing|ed)|reading|operator|radiologist|technologist|assign(?:ed)? to|composed by|signed by|reported by|author|reason|comment|note|history|annotation|address|phone|telephone|birth)\b/i;function nt(e){return/\bitem\(s\)$/.test(e)||/^\d+ item/.test(e)}function e0(e){let n=new Set;for(let t of e){let a=t.value.trim();if(a)if(t.tag==="0010,0020"||t.tag==="0010,1000")a.length>=4&&n.add(a.toLowerCase());else if(t.tag==="0010,0010")for(let x of a.split(/[\^\s]+/))x.length>=4&&n.add(x.toLowerCase());else t.tag==="0010,0030"&&/^\d{8}$/.test(a)&&n.add(a)}return[...n]}function n0(e,n,t){let a=e.value.trim();if(a.length<3||e.vr==="SQ"||nt(a))return!1;if(Zn[`${n}|${e.group}|${e.element.slice(2)}`]||!["DA","DT","TM"].includes(e.vr)&&et.test(e.name))return!0;let x=a.toLowerCase();return t.some(i=>x.includes(i))}var Pe=/\(?\s*([0-9A-Fa-f]{4})\s*,\s*([0-9A-Fa-f]{4})\s*\)?/,tt=new RegExp(`(?:^|[\\s\\[(])(${[...ln].join("|")})(?=[\\s:\\[\\]),]|$)`),at=/#\s*(?:[^,]*,)?\s*\d*\s*([A-Za-z][A-Za-z0-9]*)\s*$/,un=/^(.*?)\(\s*([0-9A-Fa-f]{4})\s*,\s*([0-9A-Fa-f]{4})\s*\)\s*(?:\(\s*Imp\.?:[^)]*\)\s*)?:\s*$/i,gn=/^VR:\s*([A-Za-z]{2})\s+Length:\s*\d+\s+Value:\s*(.*)$/i,xt=/^VR:\s*SQ\s+Sequence of\s+(\d+)\s+items?/i,it=/^(number of elements|item number)\b.*:?\s*\d*\s*$/i;function rt(e){return e.replace(/\r\n/g,`
`).replace(/\r/g,`
`)}function te(e){let n=e.trim();return n.length>=2&&(n.startsWith("'")&&n.endsWith("'")||n.startsWith('"')&&n.endsWith('"'))?n.slice(1,-1):n}function z(e,n,t,a,x){let[i,u]=e.split(","),r=Q(e),S=jn(e),c=r?.name||(n?ot(n):S.name),m=r?.keyword||n||S.keyword,d=r?.vr||a||S.vr,l=r?.category||S.category,p=r?!!r.phi:S.phi;return{tag:e,group:i.toUpperCase(),element:u.toUpperCase(),keyword:m,name:c,vr:d,value:t.trim(),category:l,phi:p,raw:x.trim(),path:e,context:""}}function ot(e){return e?e.replace(/([a-z0-9])([A-Z])/g,"$1 $2").replace(/\s+/g," ").trim():""}function st(e){let n=at.exec(e);return n?n[1]:""}function St(e){let n=/\[(.*?)\]/.exec(e);return n?n[1]:null}function Dn(e){let n=e.trim();if(!n)return null;let t=Pe.exec(n);if(t){let x=`${t[1].toUpperCase()},${t[2].toUpperCase()}`,i=n.slice(t.index+t[0].length);if(i.includes("	")){let l=i.split("	").map(p=>p.trim());for(;l.length&&!l[0];)l.shift();if(l.length){let p=l[0],g=l.length>=4&&ln.has(l[1])&&/^\d+$/.test(l[2])&&/^\d+$/.test(l[3]),T=(g?l.slice(4):l.slice(1)).join(" ").trim(),y=z(x,"",te(T),g?l[1]:"",n);return p&&!Q(x)&&(y.name=p),y}}let u=st(i),r=i.replace(/#.*$/,"").trim(),S=tt.exec(r);if(S){let l=S[1],p=r.slice(0,S.index).trim(),g=r.slice(S.index+S[0].length),T=St(g),y;if(T!==null)y=T;else{let v=g.indexOf(":");y=v>=0?te(g.slice(v+1)):te(g)}let E=u||(/^[A-Za-z][\w'().-]*$/.test(p)&&!p.includes(" ")?p:""),P=u?"":p,F=z(x,E,y,l,n);return P&&!Q(x)&&!u&&(F.name=P),F}let c=i.search(/[:=]/);if(c>=0){let l=i.slice(0,c).trim(),p=te(i.slice(c+1)),g=z(x,u,p,"",n);return l&&!Q(x)&&(g.name=l),g}let m=/^(.*?)\s{2,}(\S.*)$/.exec(i.trim());if(m){let l=m[1].trim(),p=te(m[2]),g=z(x,u,p,"",n);return l&&!Q(x)&&(g.name=l),g}let d=te(i.trim());return z(x,u,d,"",n)}let a=/^([A-Za-z][A-Za-z0-9 _'().-]{1,64}?)\s*[:=]\s*(.+)$/.exec(n);if(a){let x=$n(a[1]);if(x)return z(x.tag,x.keyword,te(a[2]),x.vr,n)}return null}function ye(e,n){let t=[],a="",x=!1;for(let i=0;i<e.length;i++){let u=e[i];x?u==='"'?e[i+1]==='"'?(a+='"',i++):x=!1:a+=u:u==='"'?x=!0:u===n?(t.push(a),a=""):a+=u}return t.push(a),t.map(i=>i.trim())}function pn(e){let n=[",",";","	"],t=null,a=1;for(let x of n){let i=e.split(x).length;i>a&&(a=i,t=x)}return t}function Cn(e){let n=e.map(x=>x.toLowerCase().replace(/[^a-z]/g,"")),t=n.some(x=>x.includes("tag")||x.includes("element")),a=n.some(x=>x.includes("value")||x.includes("data"));return t&&a}function ct(e){let n=e.split(`
`).filter(m=>m.trim().length>0);if(n.length<2)return null;let t=pn(n[0]);if(!t)return null;let a=ye(n[0],t);if(!Cn(a))return null;let x=a.map(m=>m.toLowerCase().replace(/[^a-z]/g,"")),i=x.findIndex(m=>m.includes("tag")),u=x.findIndex(m=>m.includes("keyword")||m.includes("name")||m.includes("description")||m.includes("attribute")),r=x.findIndex(m=>m==="vr"||m.includes("valuerepresentation")),S=x.findIndex(m=>m.includes("value")||m.includes("data"));if(i<0||S<0)return null;let c=[];for(let m of n.slice(1)){let d=ye(m,t),l=d[i]??"",p=Pe.exec(l);if(!p)continue;let g=`${p[1].toUpperCase()},${p[2].toUpperCase()}`,T=u>=0?d[u]??"":"",y=r>=0?d[r]??"":"",E=d[S]??"",P=z(g,/^[A-Za-z][\w]*$/.test(T)?T:"",E,y,m);T&&!Q(g)&&!P.keyword&&(P.name=T),c.push(P)}return c.length?c:null}function lt(e){return/^[0-9A-Fa-f]{8}$/.test(e)}function mt(e){if(e==null)return"";if(typeof e!="object")return String(e);let n=e;return Array.isArray(n.Value)?n.Value.map(t=>{if(t==null)return"";if(typeof t=="object"){let a=t;return typeof a.Alphabetic=="string"?a.Alphabetic:JSON.stringify(t)}return String(t)}).join("\\"):typeof n.InlineBinary=="string"?`<binary ${n.InlineBinary.length} b64 chars>`:Array.isArray(n.BulkDataURI)?"<bulk data>":""}function dt(e){let n=Array.isArray(e)?e[0]:e;if(!n||typeof n!="object")return null;let a=Object.keys(n).filter(lt);if(a.length===0)return null;let x=[];for(let i of a){let u=`${i.slice(0,4).toUpperCase()},${i.slice(4).toUpperCase()}`,r=n[i],S=r&&typeof r=="object"&&typeof r.vr=="string"?String(r.vr):"",c=mt(r);x.push(z(u,"",c,S,`${i}: ${JSON.stringify(r)}`))}return x.length?x:null}function $(e){let n=rt(e).trim();if(!n)return{entries:[],unparsedLines:[],format:"empty"};if(n.startsWith("{")||n.startsWith("["))try{let d=JSON.parse(n),l=dt(d);if(l)return dn({entries:l,unparsedLines:[],format:"json"})}catch{}let t=ct(n);if(t)return dn({entries:t,unparsedLines:[],format:"csv"});let a=n.split(`
`),x=[],i=[],u=d=>{i.length<25&&i.push(d)},r=[],S="",c="",m=0;for(;m<a.length;){let d=a[m].trim();if(m++,!d||/^-{3,}$/.test(d)||/^\(Group,\s*Element\)/i.test(d)||/^dataset:?$/i.test(d)||it.test(d))continue;let l=un.exec(d);if(l){let g=m;for(;g<a.length&&!a[g].trim();)g++;let T=g<a.length?a[g].trim():"",y=gn.exec(T),E=y?null:xt.exec(T);if(y||E){m=g+1;let P=`${l[2].toUpperCase()},${l[3].toUpperCase()}`,F=l[1].trim(),v=y?y[1].toUpperCase():"SQ",j=y?te(y[2]):`${E[1]} item(s)`,xe=z(P,"",j,v,`${d} ${T}`);F&&!Q(P)&&(xe.name=F),x.push(xe);continue}}let p=Dn(d);if(!p){u(d);continue}if(p.group==="FFFE"){let g=r[r.length-1];if(p.element==="E000"){g&&!g.open?(g.count++,g.open=!0):r.push({seqPath:c,parentPrefix:S,count:1,open:!0});let T=r[r.length-1];S=`${T.seqPath}#${T.count}`}else p.element==="E00D"&&g?(g.open=!1,S=g.parentPrefix,c=g.seqPath):p.element==="E0DD"&&g&&(r.pop(),S=g.parentPrefix,c=g.seqPath);continue}p.path=S?`${S}>${p.tag}`:p.tag,p.context=S,c=p.path,x.push(p)}return dn({entries:x,unparsedLines:i,format:"text"})}function ut(e,n){return e<n?-1:e>n?1:0}function le(e,n){if(e===n)return 0;let t=e.split(">"),a=n.split(">");for(let x=0;x<Math.min(t.length,a.length);x++){let[i,u="0"]=t[x].split("#"),[r,S="0"]=a[x].split("#"),c=ut(i,r);if(c)return c;let m=Number(u)-Number(S);if(m)return m}return t.length-a.length}function Ln(e){return e?e.split(">").map(n=>n.replace("#"," #")).join(" \u203A "):""}function dn(e){let n=new Map;for(let a of e.entries)n.set(a.path,a);let t=[...n.values()].sort((a,x)=>le(a.path,x.path));return{...e,entries:gt(t)}}function gt(e){let n=new Map;for(let a of e){if(!ce(a.group))continue;let x=Number.parseInt(a.element,16);x>=16&&x<=255&&a.value.trim()&&n.set(`${a.context}|${a.group},${a.element.slice(2)}`,a.value.trim())}let t=e0(e);return e.map(a=>{if(!ce(a.group))return a;let x=Number.parseInt(a.element,16),i="";x>=16&&x<=255?i=a.value.trim():x>=4096&&(i=n.get(`${a.context}|${a.group},${a.element.slice(0,2)}`)??"");let u=i?`${Qn}${i}`:cn,r=x>=4096&&n0(a,i,t),S=a.name==="Private tag",c=S&&x>=16&&x<=255,m=S&&i&&!c?Kn(i,a.group,a.element):void 0,d=S&&!m&&!c?Jn(i,a):"",l=m?m.name:c?"Private Creator":d||a.name,p=a.vr||m?.vr||(c?"LO":"");return{...a,name:l,vr:p,category:u,phi:a.phi||r}})}var me="0040,A730",Dt="Report context",pt="R-00363";function de(e){return e.some(n=>n.path.startsWith(`${me}#`)&&n.tag==="0040,A040")}function a0(e){return e.replace(/[>#]/g," ").replace(/\s+/g," ").trim()}function Ct(e){let n=/^(\d{4})(\d{2})(\d{2})$/.exec(e);return n?`${n[1]}-${n[2]}-${n[3]}`:e}function Lt(e){let n=/^(\d{2})(\d{2})(\d{2})?/.exec(e);return n?`${n[1]}:${n[2]}${n[3]?`:${n[3]}`:""}`:e}function x0(e){let n=new Map;for(let t of e){if(t.tag===me)continue;let a=t.context.lastIndexOf(`${me}#`);if(a<0)continue;let x=/^0040,A730#\d+/.exec(t.context.slice(a));if(!x)continue;let i=a+x[0].length,u=t.context.slice(0,i),r=t.context.slice(i),S=r?`${r.slice(1)}>${t.tag}`:t.tag,c=n.get(u);c||(c=new Map,n.set(u,c)),c.set(S,t.value)}return n}var i0={121029:{label:"Report subject name",kind:"name",valueTag:"0040,A123"},121030:{label:"Report subject ID",kind:"id",valueTag:"0040,A160"},121031:{label:"Report subject birth date",kind:"date",valueTag:"0040,A121"}};function Tn(e){if(!de(e))return[];let n=[];for(let t of x0(e).values()){let a=i0[t.get("0040,A043#1>0008,0100")??""],x=a?(t.get(a.valueTag)??"").trim():"";a&&x&&n.push({label:a.label,kind:a.kind,tag:a.valueTag,value:x})}return n}function t0(e){return Number(/#(\d+)$/.exec(e)?.[1]??0)}function It(e){let n=e.lastIndexOf(`>${me}#`);return n<0?"":e.slice(0,n)}function r0(e,n){return{code:e.get(`${n}#1>0008,0100`)??"",scheme:e.get(`${n}#1>0008,0102`)??"",meaning:e.get(`${n}#1>0008,0104`)??""}}function Tt(e){let n=[];for(let t=1;e.has(`0040,A300#${t}>0040,A30A`)||e.has(`0040,A300#${t}>0040,08EA#1>0008,0100`);t++){let a=e.get(`0040,A300#${t}>0040,A30A`)??"",x=e.get(`0040,A300#${t}>0040,08EA#1>0008,0100`)??"";n.push([a,x==="1"?"":x].filter(Boolean).join(" "))}return n.join(", ")}function yt(e,n){switch(e){case"TEXT":return n.get("0040,A160")??"";case"PNAME":return(n.get("0040,A123")??"").replace(/\^/g," ").trim();case"DATE":return Ct(n.get("0040,A121")??"");case"TIME":return Lt(n.get("0040,A122")??"");case"DATETIME":return n.get("0040,A120")??"";case"UIDREF":return n.get("0040,A124")??"";case"CODE":{let t=r0(n,"0040,A168");return t.meaning||t.code}case"NUM":return Tt(n);default:return""}}function Pt(e){let n=new Map;for(let a of e.keys()){let x=It(a),i=n.get(x)??[];i.push(a),n.set(x,i)}let t=a=>(n.get(a)??[]).sort((x,i)=>t0(x)-t0(i)).map(x=>{let i=e.get(x),u=(i.get("0040,A040")??"").trim(),r=r0(i,"0040,A043");return{relationship:(i.get("0040,A010")??"").trim(),valueType:u,code:r.code,label:a0(r.meaning||r.code)||"(unnamed)",value:yt(u,i),children:t(x)}});return t("")}function In(e,n){return!!e&&e.valueType!=="CONTAINER"&&n.relationship!=="CONTAINS"&&n.relationship!=="HAS OBS CONTEXT"&&n.children.length===0}function ft(e){let n=e.children.filter(x=>In(e,x)),t=e.value,a=[];for(let x of n)x.code===pt?t=`${t} \xB1 ${x.value}`.trim():a.push(`${x.label}: ${x.value}`);return a.length?`${t} (${a.join("; ")})`.trim():t}function o0(e,n,t,a,x,i){let u=n.filter(m=>!In(e,m)),r=m=>m.code||m.label,S=new Map;for(let m of u)S.set(r(m),(S.get(r(m))??0)+1);let c=new Map;for(let m of u){let d=r(m),l=m.label;if((S.get(d)??0)>1){let y=m.children.find(E=>!In(m,E));if(y){let E=y.valueType==="TEXT"||y.valueType==="CODE",P=a0(E?`${y.label} ${y.value}`:y.label);d=`${d}~${y.code||P}${E?` ${y.value}`:""}`,l=`${l}: ${P}`}}let p=(c.get(d)??0)+1;c.set(d,p),p>1&&(d=`${d}~${p}`,l=`${l} (${p})`);let g=m.valueType==="CONTAINER",T=x||(g?l:"");g||i.push({entry:{tag:m.code,group:"",element:"",keyword:l,name:l,vr:m.valueType,value:ft(m),category:x||Dt,phi:m.code in i0,raw:"",path:[...t,d].join(">"),context:a.join(">")}}),o0(m,m.children,[...t,d],[...a,l],T,i)}}function s0(e){if(!de(e))return e;let n=[];o0(null,Pt(x0(e)),[],[],"",n);let t=n.map(i=>i.entry),a=[],x=!1;for(let i of[...e].sort((u,r)=>le(u.path,r.path)))i.path===me?(a.push(...t),x=!0):i.path.startsWith(`${me}#`)||a.push(i);return x||a.push(...t),a.map((i,u)=>({...i,order:u}))}function S0(e){return e.trim()}function At(e){let n=e.filter(a=>a.length>0);if(!n.length||!n.every(a=>a.every(x=>x.order!==void 0)))return null;let t=new Map;return n.forEach((a,x)=>{let i=[...a].sort((S,c)=>S.order-c.order),u=-1,r=0;for(let S of i){let c=t.get(S.path);c!==void 0?(u=c,r=0):(r++,t.set(S.path,x===0?S.order:u+r*1e-4))}}),t}function c0(e,n,t=[]){let a=new Map(e.map(d=>[d.path,d])),x=new Map(n.map(d=>[d.path,d])),i=new Map(t.map(d=>[d.path,d])),u=new Set([...a.keys(),...x.keys(),...i.keys()]),r=[e.length>0,n.length>0,t.length>0].filter(Boolean).length,S=[];for(let d of u){let l=a.get(d),p=x.get(d),g=i.get(d),T=l||p||g,y=d,E=!!l,P=!!p,F=!!g,v=l?.value??"",j=p?.value??"",xe=g?.value??"",Ee=[E&&v,P&&j,F&&xe].filter(pe=>pe!==!1),Oe=[E,P,F].filter(Boolean).length,oe;Oe===r?oe=Ee.every(Fe=>S0(Fe)===S0(Ee[0]))?"match":"different":Oe===1?oe=E?"only-a":P?"only-b":"only-c":oe="partial",S.push({tag:T.tag,path:y,context:T.context,keyword:l?.keyword||p?.keyword||g?.keyword||T.keyword,name:l?.name||p?.name||g?.name||T.name,vr:l?.vr||p?.vr||g?.vr||T.vr,category:l?.category||p?.category||g?.category||T.category,phi:T.phi,a:v,b:j,c:xe,hasA:E,hasB:P,hasC:F,status:oe})}let c=At([e,n,t]);if(c){for(let d of S)d.order=c.get(d.path);S.sort((d,l)=>d.order-l.order)}else S.sort((d,l)=>le(d.path,l.path));let m={totalTags:S.length,match:S.filter(d=>d.status==="match").length,different:S.filter(d=>d.status==="different").length,partial:S.filter(d=>d.status==="partial").length,onlyA:S.filter(d=>d.status==="only-a").length,onlyB:S.filter(d=>d.status==="only-b").length,onlyC:S.filter(d=>d.status==="only-c").length,countA:e.length,countB:n.length,countC:t.length};return{rows:S,summary:m}}function l0(e){return[...e].sort((n,t)=>n.order!==void 0&&t.order!==void 0?n.order-t.order:le(n.path,t.path)).map(n=>({tag:n.tag,path:n.path,context:n.context,keyword:n.keyword,name:n.name,vr:n.vr,category:n.category,phi:n.phi,a:n.value,b:"",c:"",hasA:!0,hasB:!1,hasC:!1,status:"only-a"}))}var Et={brand:"DICOM Tag Compare",panelResults:"Results",phiPill:"Nothing leaves your browser",phiPillTitle:"Parsing and comparison run entirely client-side \u2014 nothing you paste or upload is sent anywhere.",privacyTitle:"Nothing leaves your browser",privacyLead:"DICOM Tag Compare parses and compares your tag dumps entirely on your device. There is no upload, no account, and no server-side log.",privacyHowTitle:"How this works",privacyHowBody:"Pasted text and uploaded .txt files are read by JavaScript running in this browser tab. Nothing is sent over the network \u2014 the page works the same with your Wi-Fi off once it has loaded.",privacyBenefitsTitle:"Why that matters",privacyBenefit1:"Safe to paste real tag dumps from your own systems for a quick QA or migration check.",privacyBenefit2:"No account, no server database, no retention policy to worry about.",privacyBenefit3:"Still prefer synthetic values when sharing a screenshot with someone else.",privacyLimitsTitle:"Limits to know",privacyLimit1:"Refreshing or closing the tab clears everything \u2014 there is no save, sync, or history.",privacyLimit2:"This is a comparison aid, not a validator: it does not check conformance against an IOD or transfer syntax.",privacyLimit3:"Sequences are shown flattened (not nested) in this version.",privacyPolicyLink:"Read the full privacy policy",close:"Close",help:"Help",helpTitle:"How to use DICOM Tag Compare",helpFormatsTitle:"Accepted formats",helpFormatsBody:'Paste or upload output from pydicom (dataset print), DCMTK dcmdump, dcm4che, two-line PACS-viewer exports ("Name (tag) :" followed by "VR: XX  Length: N  Value: \u2026", sequences included), a DICOM JSON model (PS3.18 Annex F), a CSV/TSV with Tag/Description/VR/Value columns, or simple "Keyword: value" lines. The parser tries each in turn and best-effort-matches whatever it recognizes on each line.',helpMaskTitle:'"Mask patient info" toggle',helpMaskBody:"Hides values for tags that are commonly patient-identifying (name, ID, birth date, address, referring/performing physician, and similar) behind dots, without changing the underlying data. Handy before taking a screenshot.",helpLimitsTitle:"What this is not",helpLimitsBody:"This is an educational comparison aid for radiology IT, not a DICOM conformance validator and not a full standard data dictionary \u2014 unrecognized tags are shown with their raw hex and value so you can still compare them.",config:"Config",configTitle:"Configuration",configSubtitle:"Display and links for DICOM Tag Compare",configDisplay:"Display",configLanguage:"Language",configTheme:"Theme",configActions:"Actions",configLinks:"Links",configAbout:"About DICOM Tag Compare",configHl7:"HL7 Message Analyzer",configFhir:"FHIR Message Analyzer",configHome:"Back to site",about:"About",hl7:"HL7 Message Analyzer",fhir:"FHIR Message Analyzer",datasetALabel:"Dataset A",datasetBLabel:"Dataset B",datasetCLabel:"Dataset C",datasetANamePlaceholder:"Label, e.g. \u201COld PACS export\u201D",datasetBNamePlaceholder:"Label, e.g. \u201CNew VNA export\u201D",datasetCNamePlaceholder:"Label, e.g. \u201CThird opinion export\u201D",addDatasetB:"+ Add dataset B",addDatasetBTitle:"Add a second dataset to compare against A",removeDatasetBTitle:"Remove dataset B",addDatasetC:"+ Add dataset C",addDatasetCTitle:"Compare a third dataset alongside A and B",removeDatasetCTitle:"Remove dataset C",pastePlaceholder:"Paste a tag dump here (pydicom, dcmdump, dcm4che, DICOM JSON, CSV, or Keyword: value lines)\u2026",loadSample:"Load a sample\u2026",importFile:"Upload .txt",importFileTitle:"Upload a .txt file with a DICOM tag dump \u2014 read locally, never uploaded to a server",clear:"Clear",scrubDone:"Scrubbed {n} patient fields in this browser.",scrubDoneOne:"Scrubbed 1 patient field in this browser.",scrubMissed:" {n} could not be replaced: check them by hand.",scrubUndo:"Undo scrub",scrubStorageTitle:"Where is it kept?",scrubStorageBody:"Only in the memory of this browser tab (the text box). It is not saved to local storage, cookies, IndexedDB or your user profile, and not sent anywhere. Refreshing or closing the tab discards it. Your browser can keep unsaved form text for its own tab or crash recovery (for example Firefox\u2019s session-restore file in your profile); that is browser behaviour outside this site. Only your theme and cookie choices are remembered, in local storage.",statusEmpty:"No tags parsed yet",statusOne:"1 tag parsed",statusMany:"{n} tags parsed",compareButton:"Compare",viewToggleLabel:"Layout",viewInput:"Tags",viewInputTitle:"Full screen: raw DICOM tags only",viewSplit:"Split",viewSplitTitle:"Split screen: tags and results 50/50",viewResults:"Results",viewResultsTitle:"Full screen: comparison results only",resultsTitle:"Results",resultsSubtitleEmpty:"Paste or upload at least one dataset to see tags here.",resultsSubtitleSingle:"Showing dataset A only \u2014 add dataset B to compare.",resultsSubtitleCompare:"Comparing dataset A against dataset B.",resultsSubtitleCompareTriple:"Comparing datasets A, B, and C.",summaryTotal:"Unique tags",summaryMatch:"Matching",summaryDifferent:"Different",summaryOnlyA:"Only in A",summaryOnlyB:"Only in B",summaryOnlyC:"Only in C",summaryPartial:"Partial overlap",filterAll:"All",filterDifferences:"Differences only",filterMatch:"Matching",filterOnlyA:"Only in A",filterOnlyB:"Only in B",filterOnlyC:"Only in C",filterPartial:"Partial",searchPlaceholder:"Filter by tag or keyword, e.g. 0010 or PatientName\u2026",groupByCategory:"Group by module",srView:"Report view",srViewTitle:"Structured report detected: show one row per measurement, matched by meaning instead of by position. Turn off for the raw tag list",groupNavLabel:"Jump to group",sidebarLabel:"Results controls",sidebarSummary:"Summary",summaryToggleTitle:"Show or hide the comparison counts (hidden by default while only one dataset is loaded)",sidebarShow:"Show",sidebarView:"View",sidebarExport:"Export",maskPhi:"Mask patient info",maskPhiTitle:"Hide values of patient-identifying tags on screen \u2014 display only, does not change the data",exportCsv:"Export CSV",exportCsvTitle:"Download the current (filtered) rows as CSV",exportJson:"Export JSON",exportJsonTitle:"Download the current (filtered) rows as JSON",colTag:"Tag",colKeyword:"Attribute",colVr:"VR",colValue:"Value",colValueA:"Value \u2014 A",colValueB:"Value \u2014 B",colValueC:"Value \u2014 C",colStatus:"Status",statusMatchBadge:"Match",statusDifferentBadge:"Different",statusPartialBadge:"Partial",statusOnlyABadge:"Only A",statusOnlyBBadge:"Only B",statusOnlyCBadge:"Only C",emptyStateTitle:"Nothing parsed yet",emptyStateBody:"Paste a tag dump into dataset A (and optionally B), then press Compare \u2014 or load a sample to see it in action.",privateTagCredit:"Private tag names come from the pydicom / GDCM private dictionary (MIT / BSD-style licences). Private tags the dictionary does not know are listed as \u201CPrivate tag\u201D under their creator.",noResultsTitle:"No matching tags",noResultsFilter:"No tags match the current filter or search.",unparsedWarning:e=>`${e} line${e===1?"":"s"} could not be read as a DICOM tag and ${e===1?"was":"were"} skipped.`,maskedValue:"\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022",appTitle:"DICOM Tag Compare",appDescription:"Paste or upload two DICOM tag dumps and compare them side by side: tag, attribute name, VR, and value, with matches and differences highlighted. Nothing is uploaded."},m0={en:Et};function d0(e="en"){return m0[e]??m0.en}function u0(e){return","}function Ot(e,n){let t=e??"";return t.includes('"')||t.includes("\r")||t.includes(`
`)||t.includes(n)?`"${t.replace(/"/g,'""')}"`:t}function g0(e,n,t){return`${[e,...n].map(x=>x.map(i=>Ot(i,t)).join(t)).join(`\r
`)}\r
`}function yn(e,n){return`${e.map(a=>a.trim()).filter(a=>a&&a!=="\u2014").map(a=>a.replace(/[^\w.-]+/g,"-").replace(/^-+|-+$/g,"")).filter(Boolean).join("-")||"message"}-${n}.csv`}function D0(e,n){let t=URL.createObjectURL(n),a=document.createElement("a");a.href=t,a.download=e,a.rel="noopener",document.body.appendChild(a),a.click(),a.remove(),window.setTimeout(()=>URL.revokeObjectURL(t),1e3)}function p0(e,n){D0(e,new Blob([`\uFEFF${n}`],{type:"text/csv;charset=utf-8"}))}function C0(e,n){return yn(e,n).replace(/\.csv$/i,".json")}function L0(e,n){let t=`${JSON.stringify(n,null,2)}
`;D0(e,new Blob([t],{type:"application/json;charset=utf-8"}))}function O(e){return String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}var ae={trustLine:"Runs in this browser. Nothing you paste is uploaded.",trustMore:"How it works",snippetsAndRemember:"Snippets and remember",exportMenu:"Export",compareWith:"Compare\u2026",nextMessages:"Next messages and templates",stubNote:"Generated replies are stubs. Check them before sending to a live interface.",scrubPromptTitle:"Patient identification found. Scrub it first?",scrubPromptBody:"Your paste contains patient identification (listed below). Scrubbing replaces those values with synthetic ones before anything is processed.",scrubPromptNote:"Scrubbing is the default: Enter or Esc scrubs.",scrubPromptWarningTitle:"Nothing is uploaded",scrubPromptWarning:"Everything runs in this browser tab. Your paste is never sent to a server, scrubbed or not. If you keep it as pasted, the patient data stays visible on this screen and in any export or screenshot, and this tool is not responsible for any errors in the processing.",scrubPromptYes:"Yes, scrub (recommended)",scrubPromptNo:"No, keep as pasted",scrubUndo:"Undo scrub",scrubUndone:"Scrub undone. Original message restored.",wrongFormatFhir:"This looks like FHIR JSON, not an HL7 v2 message.",wrongFormatHl7:"This looks like an HL7 v2 message, not FHIR JSON.",openFhirAnalyzer:"Open the FHIR analyzer",openHl7Analyzer:"Open the HL7 analyzer",phiPill:"Client-side only",phiPillTitle:"How client-side only works \u2014 nothing is uploaded",privacyTitle:"Client-side only",privacyHowTitle:"How it works",privacyHowBody:"Parse, inspect, scrub, compare, and file import/export all run as JavaScript on this device. \u201CRemember last message\u201D keeps a copy in this browser\u2019s local storage, and saved snippets are kept there too until you delete them. Neither is sent to a server. Closing the tab without Remember forgets the paste, but not your saved snippets.",privacyBenefitsTitle:"Benefits",privacyLimitsTitle:"Limits",privacyLimit2:"\u201CRemember last message\u201D and saved snippets live in this browser profile. Anyone who uses this device can open them.",privacyLimit3:"Downloads, the clipboard, screenshots, and browser extensions are outside this guarantee.",privacyPolicyLink:"Also named in the site privacy policy",compare:"Compare",compareTitle:"Compare messages",runCompare:"Compare",loadA:"Original \u2192 A",loadB:"Response \u2192 B",msgA:"Message A",msgB:"Message B",help:"Help",helpTitle:"Analyzer help",config:"Config",close:"Close",relatedLabel:"Related messages",inspectDescCol:"Description",snippets:"Snippets",saveSnippet:"Save",loadSnippet:"Load snippet\u2026",deleteSnippet:"Delete",snippetNamePrompt:"Name this snippet. It stays in this browser\u2019s storage until you delete it, so avoid saving real patient data on a shared computer.",configTitle:"Configuration",configSubtitle:"Display and links",configDisplay:"Display",configLanguage:"Language",configTheme:"Theme",configRemember:"Remember last message (this browser only)",configActions:"Actions",configLinks:"Links",configAbout:"About this tool",configWorklist:"Worklist simulator",configAdmin:"PACS Admin simulator",configHome:"Back to the home page",remember:"Remember last message in this browser",showEmpty:"Show empty",inspectOverview:"Overview",inspectStructure:"Structure",inspectSearch:"Filter fields",inspectFlatEmpty:"No fields match this filter.",exportCsv:"Export CSV",exportJson:"Export JSON",importFile:"Import",importEmpty:"The file is empty",importWrongFhir:"That file looks like FHIR \u2014 open it in the FHIR analyzer",importWrongHl7:"That file looks like HL7 \u2014 open it in the HL7 analyzer",backOriginal:"Back to original",panelMessage:"Message",panelMessageSub:"Original paste \u2014 always kept",panelInspect:"Inspect",panelRespond:"Respond",loadSample:"Load sample\u2026",load:"Load",parse:"Parse",scrub:"Scrub PHI",clear:"Clear",copy:"Copy"};var fe=null;function I0(e=[],n){if(fe)return fe;let t=document.createElement("dialog");t.className="az-scrub-prompt",t.setAttribute("aria-labelledby","az-scrub-prompt-title"),t.setAttribute("aria-describedby","az-scrub-prompt-body"),t.innerHTML=`
    <h2 class="az-scrub-prompt-title" id="az-scrub-prompt-title"></h2>
    <p class="az-scrub-prompt-body" id="az-scrub-prompt-body"></p>
    <ul class="az-scrub-prompt-fields" data-fields hidden></ul>
    <p class="az-scrub-prompt-note" data-note hidden></p>
    <div class="az-scrub-prompt-warning" role="note">
      <strong data-warning-title></strong>
      <span data-warning></span>
    </div>
    <div class="az-scrub-prompt-warning" role="note" data-storage hidden>
      <strong data-storage-title></strong>
      <span data-storage-body></span>
    </div>
    <div class="az-scrub-prompt-actions">
      <button type="button" class="az-action-btn" data-answer="no"></button>
      <button type="button" class="az-action-btn az-action-btn-primary" data-answer="yes"></button>
    </div>`;let a=(u,r)=>{t.querySelector(u).textContent=r};a(".az-scrub-prompt-title",ae.scrubPromptTitle),a(".az-scrub-prompt-body",ae.scrubPromptBody),a("[data-warning-title]",ae.scrubPromptWarningTitle),a("[data-warning]",ae.scrubPromptWarning),a('[data-answer="yes"]',ae.scrubPromptYes),a('[data-answer="no"]',ae.scrubPromptNo),n&&(a("[data-storage-title]",n.title),a("[data-storage-body]",n.body),t.querySelector("[data-storage]").hidden=!1);let x=t.querySelector("[data-note]");if(x.textContent=ae.scrubPromptNote,x.hidden=!1,e.length){let u=t.querySelector("[data-fields]");for(let r of e){let S=document.createElement("li");S.textContent=r,u.append(S)}u.hidden=!1}let i=document.activeElement instanceof HTMLElement?document.activeElement:null;return fe=new Promise(u=>{let r=!1;t.addEventListener("click",S=>{let c=S.target.closest("[data-answer]");c&&(r=c.dataset.answer==="yes",t.close())}),t.addEventListener("cancel",()=>{r=!0}),t.addEventListener("close",()=>{t.remove(),fe=null,i?.isConnected&&i.focus(),u(r)})}),document.body.append(t),t.showModal(),t.querySelector('[data-answer="yes"]')?.focus(),fe}var ue={"0010,0010":{label:"Patient\u2019s Name",kind:"name"},"0010,0020":{label:"Patient ID",kind:"id"},"0010,0021":{label:"Issuer of Patient ID",kind:"id"},"0010,0030":{label:"Patient\u2019s Birth Date",kind:"date"},"0010,0032":{label:"Patient\u2019s Birth Time",kind:"time"},"0010,1000":{label:"Other Patient IDs",kind:"id"},"0010,1001":{label:"Other Patient Names",kind:"name"},"0010,1040":{label:"Patient\u2019s Address",kind:"text"},"0010,1060":{label:"Patient\u2019s Mother\u2019s Birth Name",kind:"name"},"0010,1090":{label:"Medical Record Locator",kind:"id"},"0010,2154":{label:"Patient\u2019s Telephone Numbers",kind:"phone"}};function T0(e){let n=[];for(let x of $(e).entries){let i=ue[x.tag];i&&x.value.trim()&&!n.includes(i.label)&&n.push(i.label)}let t=$(e).entries;for(let x of Tn(t))n.includes(x.label)||n.push(x.label);let a=y0(t).length;return a&&n.push(`Private tags that may identify people (${a})`),n}function y0(e){return e.filter(n=>ce(n.group)&&n.phi&&n.value.trim())}function P0(e){let n=new Map;for(let t of y0($(e).entries))n.set(`${t.tag}|${t.value.trim()}`,{label:"Private tags that may identify people",kind:"private"});return n}function Ft(e){let n=2166136261;for(let t=0;t<e.length;t++)n^=e.charCodeAt(t),n=Math.imul(n,16777619);return n>>>0}var Ae=(e,n)=>String(e).padStart(n,"0");function ht(e,n){let t=Ft(n),a=t.toString(36).toUpperCase().padStart(7,"0").slice(-7);switch(e){case"name":return`ANON^${a}`;case"id":return`ANON${a}`;case"date":return`${1930+t%70}${Ae(1+(t>>>8)%12,2)}${Ae(1+(t>>>16)%28,2)}`;case"time":return`${Ae((t>>>4)%24,2)}${Ae((t>>>12)%60,2)}00`;case"phone":return`555-01${Ae(t%100,2)}`;case"private":return`ANON-PRIVATE-${a}`;default:return`ANON ADDRESS ${a}`}}function ge(e,n){return n.split("\\").map(t=>t.trim()?ht(e,t.trim()):t).join("\\")}function Ve(e,n,t){if(Array.isArray(e)){for(let x of e)Ve(x,n,t);return}if(!e||typeof e!="object")return;let a=e;for(let x of Object.keys(a))if(/^[0-9A-Fa-f]{8}$/.test(x)){let i=`${x.slice(0,4).toUpperCase()},${x.slice(4).toUpperCase()}`,u=ue[i],r=a[x];u&&r&&typeof r=="object"&&Array.isArray(r.Value)?(r.Value=r.Value.map(S=>{if(S&&typeof S=="object"){let m={...S};for(let[d,l]of Object.entries(m))typeof l=="string"&&l.trim()&&(m[d]=ge(u.kind,l));return m}let c=S==null?"":String(S);return c.trim()?ge(u.kind,c):S}),n.add(u.label),t.n++):Ve(a[x],n,t)}else Ve(a[x],n,t)}function Rt(e){let n=e.trim();if(!n.startsWith("{")&&!n.startsWith("["))return null;let t;try{t=JSON.parse(n)}catch{return null}let a=new Set,x={n:0};return Ve(t,a,x),x.n?{text:JSON.stringify(t,null,2),changed:!0,fields:[...a],missed:0}:null}function Ut(e,n){return e.includes(n)||e.includes('"')||/[\r\n]/.test(e)?`"${e.replace(/"/g,'""')}"`:e}function vt(e){let n=e.replace(/\r\n/g,`
`).replace(/\r/g,`
`).split(`
`),t=n.findIndex(l=>l.trim());if(t<0)return null;let a=pn(n[t]);if(!a)return null;let x=ye(n[t],a);if(!Cn(x))return null;let i=x.map(l=>l.toLowerCase().replace(/[^a-z]/g,"")),u=i.findIndex(l=>l.includes("tag")),r=i.findIndex(l=>l.includes("value")||l.includes("data"));if(u<0||r<0)return null;let S=new Set,c=P0(e),m=!1,d=n.map((l,p)=>{if(p<=t||!l.trim())return l;let g=ye(l,a),T=Pe.exec(g[u]??"");if(!T)return l;let y=`${T[1].toUpperCase()},${T[2].toUpperCase()}`,E=ue[y]??c.get(`${y}|${(g[r]??"").trim()}`);return!E||!(g[r]??"").trim()?l:(g[r]=ge(E.kind,g[r]),S.add(E.label),m=!0,g.map(P=>Ut(P,a)).join(a))});return m?{text:d.join(`
`),changed:m,fields:[...S],missed:0}:null}function Mt(e){let n=/\s+#\s*\d+\s*,\s*\d+\s/.exec(e);return n?n.index:e.length}function Nt(e,n,t){let a=Pe.exec(e),x=a?a.index+a[0].length:0,i=Mt(e),r=e.slice(x,i).lastIndexOf(n);if(r>=0){let c=x+r;return e.slice(0,c)+ge(t,n)+e.slice(c+n.length)}let S=e.lastIndexOf("	");return S>=0&&e.slice(S+1).trim()?e.slice(0,S+1)+ge(t,e.slice(S+1).trim()):null}function bt(e){let n=e.replace(/\r\n/g,`
`).replace(/\r/g,`
`).split(`
`),t=new Set,a=0,x=!1,i=null,u=P0(e),r=new Map;for(let c of Tn($(e).entries))r.set(`${c.tag}|${c.value}`,{label:c.label,kind:c.kind});return{text:n.map(c=>{let m=c.trim();if(!m)return c;if(i){let T=i,y=/^(\s*VR:\s*[A-Za-z]{2}\s+Length:\s*\d+\s+Value:\s*)(.*)$/i.exec(c);if(gn.test(m)&&y){i=null;let E=ue[T],P=y[2],F=/^["']/.test(P.trim())?P.trim()[0]:"",v=F?P.trim().slice(1,P.trim().lastIndexOf(F)>0?P.trim().lastIndexOf(F):void 0):P.trim();return v.trim()?(t.add(E.label),x=!0,`${y[1]}${F}${ge(E.kind,v)}${F}`):c}i=null}let d=un.exec(m);if(d){let T=`${d[2].toUpperCase()},${d[3].toUpperCase()}`;return ue[T]&&(i=T),c}let l=Dn(m);if(!l||!l.value.trim())return c;let p=ue[l.tag]??r.get(`${l.tag}|${l.value.trim()}`)??u.get(`${l.tag}|${l.value.trim()}`);if(!p)return c;let g=Nt(c,l.value,p.kind);return g===null?(a++,c):(t.add(p.label),x=!0,g)}).join(`
`),changed:x,fields:[...t],missed:a}}function f0(e){return Rt(e)??vt(e)??bt(e)}function C(e,n=document){return n.querySelector(e)}function De(e,n=document){return Array.from(n.querySelectorAll(e))}function wt(e){let n=e.dataset.dcmpLang;return n==="en"?n:"en"}function A0(e,n){let t;return((...a)=>{t&&window.clearTimeout(t),t=window.setTimeout(()=>e(...a),n)})}function Pn(e,n){return n===0?e.statusEmpty:n===1?e.statusOne:e.statusMany.replace("{n}",String(n))}var Bt={match:"dcmp-status-badge--match",different:"dcmp-status-badge--different",partial:"dcmp-status-badge--partial","only-a":"dcmp-status-badge--only-a","only-b":"dcmp-status-badge--only-b","only-c":"dcmp-status-badge--only-c"};function E0(e,n){switch(n){case"match":return e.statusMatchBadge;case"different":return e.statusDifferentBadge;case"partial":return e.statusPartialBadge;case"only-a":return e.statusOnlyABadge;case"only-b":return e.statusOnlyBBadge;case"only-c":return e.statusOnlyCBadge;default:return n}}function O0(e,n){let{initThemeChoice:t,syncThemeChoice:a}=n.theme,x=wt(e),i=d0(x);function u(o,s){return{key:o,textarea:C(`[data-dcmp-input="${o}"]`,s),nameInput:C(`[data-dcmp-name="${o}"]`,s),status:C(`[data-dcmp-status="${o}"]`,s),samplesSelect:C(`[data-dcmp-samples="${o}"]`,s),importBtn:C(`[data-dcmp-import="${o}"]`,s),importFile:C(`[data-dcmp-import-file="${o}"]`,s),clearBtn:C(`[data-dcmp-clear="${o}"]`,s),scrubNote:C(`[data-dcmp-scrub-note="${o}"]`,s),scrubText:C(`[data-dcmp-scrub-text="${o}"]`,s),scrubUndoBtn:C(`[data-dcmp-scrub-undo="${o}"]`,s),preScrub:null,busy:!1,entries:[],unparsed:[]}}let r={a:u("a",e),b:u("b",e),c:u("c",e)},S=C("[data-dcmp-main-stage]",e),c=De("[data-dcmp-view-btn]",e.parentElement??document),m=C("[data-dcmp-input-row]",e),d=C('[data-dcmp-panel="b"]',e),l=C('[data-dcmp-panel="c"]',e),p=C("[data-dcmp-add-b]",e),g=C("[data-dcmp-remove-b]",e),T=C("[data-dcmp-add-c]",e),y=C("[data-dcmp-remove-c]",e),E=C("[data-dcmp-compare]",e),P=C("[data-dcmp-results-sub]",e),F=C("[data-dcmp-summary]",e),v=C("[data-dcmp-summary-body]",e),j=C("[data-dcmp-summary-toggle]",e),xe=De("[data-dcmp-summary-c]",e),Ee=De(".dcmp-summary-card:not(.dcmp-summary-card--total)",e),Oe=C("[data-dcmp-show-section]",e),oe=C("[data-dcmp-toolbar]",e),pe=C("[data-dcmp-group-nav]",e),Fe=C("[data-dcmp-group-section]",e),He=C("[data-dcmp-warning]",e),ie=C("[data-dcmp-empty]",e),Ge=C("[data-dcmp-table]",e),X=C("[data-dcmp-tbody]",e),fn=C("[data-dcmp-search]",e),qe=C("[data-dcmp-group-toggle]",e),An=C("[data-dcmp-mask-toggle]",e),En=C("[data-dcmp-sr-toggle]",e),R0=C("[data-dcmp-sr-label]",e),U0=C("[data-dcmp-export-csv]",e),v0=C("[data-dcmp-export-json]",e),M0=C("[data-dcmp-th-a]",e),N0=C("[data-dcmp-th-b]",e),b0=C("[data-dcmp-th-c]",e),w0=C("[data-dcmp-th-status]",e),he=De("[data-dcmp-filter]",e),B0=De("[data-dcmp-filter-c]",e),k0=C('[data-dcmp-count="total"]',e),_0=C('[data-dcmp-count="match"]',e),V0=C('[data-dcmp-count="different"]',e),H0=C('[data-dcmp-count="partial"]',e),G0=C('[data-dcmp-count="only-a"]',e),q0=C('[data-dcmp-count="only-b"]',e),W0=C('[data-dcmp-count="only-c"]',e),M=[],Y=!1,K=!1,b=!1,Z=!1,J=!1,re="all",se=new Set,V=null,We=null,On=!1;function Fn(o){let s=o.dataset.dcmpCategoryToggle;s&&(se.has(s)?se.delete(s):se.add(s),w())}X.addEventListener("click",o=>{let s=o.target.closest("[data-dcmp-category-toggle]");s&&Fn(s)}),j.addEventListener("click",()=>{We=v.hidden,w()}),pe.addEventListener("click",o=>{let D=o.target.closest("[data-dcmp-group-jump]")?.dataset.dcmpGroupJump;if(!D)return;if(V===D){V=null,w();return}V=D,se.delete(D),w();let I=De("[data-dcmp-category-toggle]",X).find(f=>f.dataset.dcmpCategoryToggle===D);if(!I)return;let A=window.matchMedia("(prefers-reduced-motion: reduce)").matches;I.scrollIntoView({block:"start",behavior:A?"auto":"smooth"}),I.classList.remove("is-flash"),I.offsetWidth,I.classList.add("is-flash")}),X.addEventListener("keydown",o=>{if(o.key!=="Enter"&&o.key!==" ")return;let s=o.target.closest("[data-dcmp-category-toggle]");s&&(o.preventDefault(),Fn(s))});function Se(){d.hidden=!Z,l.hidden=!J,p.hidden=Z,T.hidden=!Z||J,m.dataset.bActive=String(Z),m.dataset.cActive=String(J)}function Qe(){let o=[];if(J||o.push("only-c","partial"),Z||o.push("only-b"),o.includes(re)){re="all";for(let s of he)s.setAttribute("aria-pressed",String(s.dataset.dcmpFilter==="all"))}}function hn(o=!1){Z=!0,Se(),o&&r.b.textarea.focus()}p.addEventListener("click",()=>{hn(!0),w()}),g.addEventListener("click",()=>{Z=!1,r.b.textarea.value="",r.b.nameInput.value="",ee(r.b,null),Se(),Qe(),H()}),T.addEventListener("click",()=>{J=!0,Se(),r.c.textarea.focus(),w()}),y.addEventListener("click",()=>{J=!1,r.c.textarea.value="",r.c.nameInput.value="",Se(),Qe(),H()}),Se();for(let o of["a","b"]){let s=r[o].samplesSelect;for(let D of Te){let I=document.createElement("option");I.value=D.id,I.textContent=D.label,s.appendChild(I)}s.addEventListener("change",()=>{let D=Te.find(I=>I.id===s.value);if(D){if(r.a.textarea.value=D.a,r.a.nameInput.value||(r.a.nameInput.value="A"),ee(r.a,null),D.b!==void 0)hn(),r.b.textarea.value=D.b,r.b.nameInput.value||(r.b.nameInput.value="B");else{for(let I of["b","c"])r[I].textarea.value="",r[I].nameInput.value="",ee(r[I],null);Z=!1,J=!1,Se(),Qe()}s.value="",H()}})}{let o=r.c.samplesSelect;for(let s of Te){let D=document.createElement("option");D.value=s.id,D.textContent=s.label,o.appendChild(D)}o.addEventListener("change",()=>{let s=Te.find(D=>D.id===o.value);s&&(r.c.textarea.value=s.a,r.c.nameInput.value||(r.c.nameInput.value="C"),o.value="",H())})}let Q0=A0(()=>{Object.values(r).some(o=>o.busy)||H()},350);function ee(o,s,D=null){o.preScrub=s===null?null:D,o.scrubNote&&(o.scrubNote.hidden=s===null),o.scrubText&&(o.scrubText.textContent=s??"")}async function Rn(o){try{let s=o.textarea.value;if(!s.trim())return;let D=T0(s);if(!D.length||!await I0(D,{title:i.scrubStorageTitle,body:i.scrubStorageBody}))return;let A=f0(s);if(!A.changed)return;o.textarea.value=A.text;let f=A.fields.length===1?i.scrubDoneOne:i.scrubDone.replace("{n}",String(A.fields.length)),R=A.missed?i.scrubMissed.replace("{n}",String(A.missed)):"";ee(o,f+R,s)}finally{o.busy=!1,H()}}for(let o of["a","b","c"]){let s=r[o];s.textarea.addEventListener("input",()=>{ee(s,null),Q0()}),s.textarea.addEventListener("paste",()=>{s.busy=!0,window.setTimeout(()=>{Rn(s)},0)}),s.scrubUndoBtn?.addEventListener("click",()=>{s.preScrub!==null&&(s.textarea.value=s.preScrub,ee(s,null),H())}),s.clearBtn?.addEventListener("click",()=>{s.textarea.value="",s.nameInput.value="",ee(s,null),H(),s.textarea.focus()}),s.importBtn?.addEventListener("click",()=>s.importFile?.click()),s.importFile?.addEventListener("change",async()=>{let D=s.importFile?.files?.[0];if(D)try{let I=await D.text();s.textarea.value=I,s.busy=!0,ee(s,null),await Rn(s)}catch{s.busy=!1}finally{s.importFile&&(s.importFile.value="")}})}for(let o of c)o.addEventListener("click",()=>{let s=o.dataset.dcmpViewBtn??"split";S.dataset.dcmpView=s;for(let D of c){let I=D===o;D.setAttribute("aria-pressed",String(I)),D.classList.toggle("is-active",I)}});E.addEventListener("click",H),fn.addEventListener("input",A0(w,150)),qe.addEventListener("change",w),An.addEventListener("change",w),En.addEventListener("change",H);for(let o of he)o.addEventListener("click",()=>{re=o.dataset.dcmpFilter??"all";for(let s of he)s.setAttribute("aria-pressed",String(s===o));w()});U0.addEventListener("click",()=>{let o=$e(),D=[Y,K,b].filter(Boolean).length>=2,I=D&&b,A=[i.colTag,i.colKeyword,i.colVr,D?i.colValueA:i.colValue];D&&(A.push(i.colValueB),I&&A.push(i.colValueC),A.push(i.colStatus));let f=o.map(h=>{let W=[h.context?`${Ln(h.context)} \u203A ${h.tag}`:h.tag,h.keyword||h.name,h.vr,h.a];return D&&(W.push(h.b),I&&W.push(h.c),W.push(E0(i,h.status))),W}),R=u0(x),U=g0(A,f,R);p0(yn(["dicom-tag-compare"],"rows"),U)}),v0.addEventListener("click",()=>{let o=$e(),D=[Y,K,b].filter(Boolean).length>=2,I=D&&b,A=o.map(f=>({tag:f.tag,...f.context?{path:f.path}:{},keyword:f.keyword,name:f.name,vr:f.vr,category:f.category,value:f.a,...D?{valueB:f.b,...I?{valueC:f.c}:{},status:f.status}:{}}));L0(C0(["dicom-tag-compare"],"rows"),A)}),vn("dcmp-help"),vn("dcmp-privacy");let Re=document.getElementById("dcmp-config-drawer"),Ue=document.getElementById("dcmp-config-backdrop"),z0=()=>{a(),Re?.classList.add("is-open"),Re?.setAttribute("aria-hidden","false"),Ue?.classList.add("is-visible"),Ue?.setAttribute("aria-hidden","false"),document.body.classList.add("dcmp-config-open")},ze=()=>{Re?.classList.remove("is-open"),Re?.setAttribute("aria-hidden","true"),Ue?.classList.remove("is-visible"),Ue?.setAttribute("aria-hidden","true"),document.body.classList.remove("dcmp-config-open")},Un=e.parentElement??document;Un.querySelectorAll("[data-dcmp-config-open]").forEach(o=>{o.addEventListener("click",z0)}),Un.querySelectorAll("[data-dcmp-config-close]").forEach(o=>{o.addEventListener("click",ze)}),t(),document.addEventListener("keydown",o=>{o.key==="Escape"&&document.body.classList.contains("dcmp-config-open")&&ze()});function vn(o){let s=C(`[data-${o}]`,e.parentElement??document),D=C(`[data-${o}-open]`,e.parentElement??document);if(!s)return;let I=C(`[data-${o}-close]`,s),A=C(`[data-${o}-dismiss]`,s),f=()=>{ze(),s.hidden=!1,s.setAttribute("aria-hidden","false"),D?.setAttribute("aria-expanded","true"),window.setTimeout(()=>I?.focus(),0)},R=()=>{s.hidden=!0,s.setAttribute("aria-hidden","true"),D?.setAttribute("aria-expanded","false"),C("[data-dcmp-config-open]",e.parentElement??document)?.focus()};D?.addEventListener("click",f),I?.addEventListener("click",R),A?.addEventListener("click",R),s.addEventListener("keydown",U=>{U.key==="Escape"&&R()}),document.addEventListener("keydown",U=>{U.key==="Escape"&&!s.hidden&&R()})}function H(){let o=$(r.a.textarea.value),s=$(r.b.textarea.value),D=J?$(r.c.textarea.value):{entries:[],unparsedLines:[]};r.a.entries=o.entries,r.a.unparsed=o.unparsedLines,r.b.entries=s.entries,r.b.unparsed=s.unparsedLines,r.c.entries=D.entries,r.c.unparsed=D.unparsedLines,r.a.status.textContent=Pn(i,o.entries.length),r.a.status.dataset.hasCount=String(o.entries.length>0),r.b.status.textContent=Pn(i,s.entries.length),r.b.status.dataset.hasCount=String(s.entries.length>0),r.c.status.textContent=Pn(i,D.entries.length),r.c.status.dataset.hasCount=String(D.entries.length>0),Y=o.entries.length>0,K=s.entries.length>0,b=D.entries.length>0,R0.hidden=!(de(o.entries)||de(s.entries)||de(D.entries));let I=h=>En.checked?s0(h):h,A=I(o.entries),f=I(s.entries),R=I(D.entries),U=[Y,K,b].filter(Boolean).length;U>=2?M=c0(A,f,R).rows:U===1?M=l0(Y?A:K?f:R):M=[],w()}function $e(){let o=fn.value.trim().toLowerCase();return M.filter(s=>re!=="all"&&s.status!==re?!1:o?s.tag.toLowerCase().includes(o)||s.context.toLowerCase().includes(o)||s.keyword.toLowerCase().includes(o)||s.name.toLowerCase().includes(o):!0)}function w(){Fe.hidden=!0,qe.checked||(V=null);let o=[Y,K,b].filter(Boolean).length,s=o>=2,D=s&&b;s!==On&&(On=s,We=null);let I=We??s;v.hidden=!I,j.setAttribute("aria-expanded",String(I)),j.querySelector(".dcmp-category-chevron")?.setAttribute("data-collapsed",String(!I)),N0.hidden=!s,b0.hidden=!D,w0.hidden=!s,M0.textContent=s?i.colValueA:i.colValue;for(let L of B0)L.hidden=!b;if(Oe.hidden=!s,!s&&re!=="all"){re="all";for(let L of he)L.setAttribute("aria-pressed",String(L.dataset.dcmpFilter==="all"))}let A=$e();!Y&&!K&&!b?P.textContent=i.resultsSubtitleEmpty:o===3?P.textContent=i.resultsSubtitleCompareTriple:s?P.textContent=i.resultsSubtitleCompare:P.textContent=i.resultsSubtitleSingle;let f=Y||K||b;F.hidden=!f,oe.hidden=!f;for(let L of Ee)L.hidden=!s||xe.includes(L)&&!b;if(f){let L=M.filter(_=>_.status==="match").length,k=M.filter(_=>_.status==="different").length,q=M.filter(_=>_.status==="partial").length,Xe=M.filter(_=>_.status==="only-a").length,Ye=M.filter(_=>_.status==="only-b").length,Ke=M.filter(_=>_.status==="only-c").length;k0.textContent=String(M.length),_0.textContent=String(L),V0.textContent=String(k),H0.textContent=String(q),G0.textContent=String(Xe),q0.textContent=String(Ye),W0.textContent=String(Ke)}let R=r.a.unparsed.length+r.b.unparsed.length+r.c.unparsed.length;if(R>0?(He.hidden=!1,He.textContent=i.unparsedWarning(R)):He.hidden=!0,M.length===0){Ge.hidden=!0,ie.hidden=!1,ie.querySelector("h3").textContent=i.emptyStateTitle,ie.querySelector("p").textContent=i.emptyStateBody,X.innerHTML="";return}if(A.length===0){Ge.hidden=!0,ie.hidden=!1,ie.querySelector("h3").textContent=i.noResultsTitle,ie.querySelector("p").textContent=i.noResultsFilter,X.innerHTML="";return}ie.hidden=!0,Ge.hidden=!1;let U=An.checked;if(!qe.checked){X.innerHTML=A.map(L=>Mn(L,U,s,D)).join("");return}let W=new Map;for(let L of M)L.context||W.set(L.path,L.category);let ve=L=>L.context&&W.get(L.context.split(">")[0].split("#")[0])||L.category,G=new Map;for(let L of A){let k=ve(L),q=G.get(k)??[];q.push(L),G.set(k,q)}let Ce=[...Sn.filter(L=>G.has(L)),...[...G.keys()].filter(L=>!Sn.includes(L))];pe.innerHTML=Ce.map(L=>{let k=G.get(L)?.length??0,q=se.has(L);return`<button type="button" class="dcmp-chip" data-dcmp-group-jump="${O(L)}" data-collapsed="${q}" aria-pressed="${L===V}">${O(L)} <span class="dcmp-chip-count">${k}</span></button>`}).join(""),Fe.hidden=!1;let Me=3+(s?2+(D?1:0)+1:1);X.innerHTML=Ce.map(L=>{let k=G.get(L)??[],q=se.has(L),Xe=`
          <tr class="dcmp-category-row" data-dcmp-category-toggle="${O(L)}" role="button" tabindex="0" aria-expanded="${!q}">
            <td colspan="${Me}">
              <svg class="dcmp-category-chevron" data-collapsed="${q}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M8.25 4.5l7.5 7.5-7.5 7.5" /></svg>${O(L)} (${k.length})
            </td>
          </tr>`,Ye=q?"":k.map(Ke=>Mn(Ke,U,s,D)).join("");return Xe+Ye}).join(""),V!==null&&!G.has(V)&&(V=null);let Le="";for(let L of Array.from(X.rows))L.dataset.dcmpCategoryToggle!==void 0&&(Le=L.dataset.dcmpCategoryToggle),L.classList.toggle("is-group-active",V!==null&&Le===V)}function je(o){let s=O(o||"\u2014");return/^[0-9.]{20,}$/.test(o)?s.replace(/\./g,".<wbr>"):s}function Mn(o,s,D,I){let A=s&&o.phi&&o.a?i.maskedValue:je(o.a),f=s&&o.phi&&o.b?i.maskedValue:je(o.b),R=s&&o.phi&&o.c?i.maskedValue:je(o.c),U=s&&o.phi&&o.a?" dcmp-masked":"",h=s&&o.phi&&o.b?" dcmp-masked":"",W=s&&o.phi&&o.c?" dcmp-masked":"",ve=`dcmp-row--${o.status}`,G=o.keyword?`<span class="dcmp-keyword-code">${O(o.keyword)}</span>`:"",Ce=o.context?`<span class="dcmp-tag-context">${O(Ln(o.context))}</span>`:"",Me=o.context?o.context.split(">").length:0,Le=Me?` style="padding-inline-start:${.75+Me*1.25}rem"`:"",L=o.phi?'<span class="dcmp-phi-tag">PHI</span>':"";if(!D)return`
        <tr class="${ve}">
          <td class="dcmp-col-tag"${Le}><code>${O(o.tag)}</code>${Ce}</td>
          <td class="dcmp-col-keyword"><span class="dcmp-keyword-name">${O(o.name)}${L}</span>${G}</td>
          <td class="dcmp-col-vr">${O(o.vr||"\u2014")}</td>
          <td class="dcmp-col-value dcmp-col-value-a${U}" title="${O(o.a)}">${A}</td>
        </tr>`;let k=I?`<td class="dcmp-col-value dcmp-col-value-c${W}" title="${O(o.c)}">${R}</td>`:"";return`
      <tr class="${ve}">
        <td class="dcmp-col-tag"${Le}><code>${O(o.tag)}</code>${Ce}</td>
        <td class="dcmp-col-keyword"><span class="dcmp-keyword-name">${O(o.name)}${L}</span>${G}</td>
        <td class="dcmp-col-vr">${O(o.vr||"\u2014")}</td>
        <td class="dcmp-col-value dcmp-col-value-a${U}" title="${O(o.a)}">${A}</td>
        <td class="dcmp-col-value dcmp-col-value-b${h}" title="${O(o.b)}">${f}</td>
        ${k}
        <td><span class="dcmp-status-badge ${Bt[o.status]}">${O(E0(i,o.status))}</span></td>
      </tr>`}w()}var F0={initThemeChoice:()=>{},syncThemeChoice:()=>{}};var h0=document.getElementById("dcmp-workbench");h0&&O0(h0,{theme:F0});})();
