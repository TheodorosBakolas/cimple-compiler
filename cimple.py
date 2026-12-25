#Theodoros Bakolas

import sys

keywords=['program', 'declare',
'if', 'else', 'while',
'switchcase', 'forcase', 'incase', 'case', 'default',
'not', 'and', 'or',
'function', 'procedure', 'call', 'return', 'in', 'inout',
'input', 'print']


class Token:
# Properties : tokenType, tokenString , lineNo
    def __init__(self , tokenType , tokenString , lineNo ):
        self.tokenType = tokenType
        self.tokenString = tokenString
        self.lineNo = lineNo
        
class Scope:
    def __init__(self):
        self.nestingLevel = 0
        self.entityList = []
    
class Entity:
    def __init__(self, Name, Offset, startQuad, arguments):
        self.Name = Name
        self.Offset = Offset
        self.startQuad = startQuad
        self.arguments = arguments
        
        
        

class LexicalAnalysis:

    def __init__(self, file):
        self.file = file
        self.char = file.read(1)
        self.tokenType = ''
        self.line = 1
        
    def lex(self):
        state ='initialState'

        while self.char.isspace():
            if(self.char=='\n'):
                self.line+=1
            self.char=self.file.read(1)

        while state != 'finalState':
            if state == 'initialState':
                if self.char.isdigit():
                    state='dig'
                    self.tokenType = 'number'
                elif self.char.isalpha():
                    state='idk'
                    self.tokenType = 'identifier/keyword'
                elif self.char == '+' or self.char == '-':
                    state='finalState'
                    self.tokenType = 'addOperator'
                elif self.char == '*' or self.char == '/':
                    state='finalState'
                    self.tokenType = 'mulOperator'
                elif self.char == '(':
                    state = 'finalState'
                    self.tokenType = 'left_parenthesis'
                elif self.char == ')':
                    state = 'finalState'
                    self.tokenType = 'right_parenthesis'
                elif self.char == '{':
                    state = 'finalState'
                    self.tokenType = 'left_brace'
                elif self.char == '}':
                    state = 'finalState'
                    self.tokenType = 'right_brace'
                elif self.char == '[':
                    state = 'finalState'
                    self.tokenType = 'left_bracket'
                elif self.char == ']':
                    state = 'finalState'
                    self.tokenType = 'right_bracket'
                elif self.char == ',':
                    state = 'finalState'
                    self.tokenType = 'comma'
                elif self.char == ';':
                    state = 'finalState'
                    self.tokenType = 'semi_colon'
                elif self.char == ':':
                    state = 'asgn'
                    self.tokenType = 'colon'
                elif self.char == '<':
                    state = 'smaller'
                    self.tokenType = 'relOperator'
                elif self.char == '>':
                    state = 'larger'
                    self.tokenType = 'relOperator'
                elif self.char == '=':
                    state = 'finalState'
                    self.tokenType = 'relOperator'
                elif self.char == '#':
                    state = 'rem'
                    self.tokenType = 'comment'
                elif self.char == '.':
                    state = 'finalState'
                    self.tokenType = 'full_stop'
                elif self.char == '':
                    state ='finalState'
                else :
                    print("LexicalAnalysisError: Unknown Character "+self.char+" in line "+self.line+".")
                    exit(1)
                tokenString = self.char
               

            elif state == 'dig':
                if self.char.isdigit():
                    tokenString += self.char
                    if (int(tokenString)>4294967295 or int(tokenString)<-4294967295):
                        print("LexicalAnalysisError: The range of Integers supprted by Cimple is between 4294967295 and -4294967295 in line "+self.line+".")
                else:
                    if self.char.isalpha():
                        print("LexicalAnalysisError: Variable names must begin with a character in line "+self.line+".")
                        exit(1)
                    else:
                        state = 'finalState'
                        self.file.seek(self.file.tell()-1)
            elif state == 'idk':
                if self.char.isalpha() or self.char.isdigit():
                    tokenString += self.char
                    if (len(tokenString)>30):
                        print("LexicalAnalysisError: Variable can't longer than 30 characters in line "+self.line+".")
                        exit(1)
                else:
                    state = 'finalState'
                    self.file.seek(self.file.tell()-1)
            elif state == 'asgn':
                if self.char == '=':
                    tokenString += self.char
                    state = 'finalState'
                    self.tokenType = 'assignment'
                else:
                    print("LexicalAnalysisError: Assignment operator must be := in line "+self.line+".")
                    exit(1)
            elif state == 'smaller':
                if self.char=='=':
                    tokenString += self.char
                    state = 'finalState'
                elif self.char=='>':
                    tokenString += self.char
                    state = 'finalState'
                elif(self.char.isdigit() or self.char.isalpha() or self.char.isspace()):
                    state = 'finalState'
                    self.file.seek(self.file.tell()-1)
                else:
                    print("LexicalAnalysisError: Unknown Character "+self.char+" in line "+self.line+".")
                    exit(1)
            elif state == 'larger':
                if self.char=='=':
                    tokenString += self.char
                    state = 'finalState'
                elif(self.char.isdigit() or self.char.isalpha() or self.char.isspace()):
                    state = 'finalState'
                    self.file.seek(self.file.tell()-1)
                else:
                    print("LexicalAnalysisError: Unknown Character "+self.char+" in line "+self.line+".")
                    exit(1)
            elif state == 'rem':
                while self.char != "#":
                    tokenString += self.char
                    if(self.char==''):
                        print("LexicalAnalysisError: Cannot find the end of comment block in line "+self.line+".")
                        exit(1)
                    self.char=self.file.read(1)
                tokenString += self.char
                state = 'finalState'
                self.char=self.file.read(1)
                return self.lex()
                
            self.char=self.file.read(1)

        if self.tokenType == "identifier/keyword":
            if tokenString in keywords:
                self.tokenType = tokenString+"_tk"
            else:
                self.tokenType = "identifier"
        #print('tokenType =',self.tokenType, tokenString, self.line)
        return Token(self.tokenType,tokenString, self.line)
    
class SyntaxAnalysis:
    
    def __init__(self):
        filepath = str(sys.argv[1])
        file = open(filepath, "r")
        self.lex = LexicalAnalysis(file)
        self.programName =''
        self.variables=[]
        self.token = Token('','', '')
        self.nextquadnum = -1
        self.quadlist =[]
        self.tempcounter = -1
        self.makeC = 1
        self.scopeList = []
                        
    def program(self):
        self.token = self.lex.lex()
        if (self.token.tokenType == "program_tk"):
            self.token = self.lex.lex()
            if (self.token.tokenType == "identifier"):
                self.programName = self.token.tokenString
                print("Program :"+self.programName)
                self.token = self.lex.lex()
                self.block(self.programName)
                if (self.token.tokenType == "full_stop"):
                    print("Program succefully compiled.")
                    self.token = self.lex.lex()
                    if(self.token.tokenString!=''):
                        print("SyntaxAnalysisWarning: Characters after full_stop in line ",self.token.lineNo,".")   
                else:
                    print("SyntaxAnalysisError: Missing '.' at the end of the program in line ",self.token.lineNo,".")
                    exit(1)
            else:
                print("SyntaxAnalysisError: Missing program name in line ",self.token.lineNo,".")
                exit(1)
        else:
            print("SyntaxAnalysisError: Missing keyword 'program' in line ",self.token.lineNo,".")
            exit(1)

        self.createIntermediateCode()
        if (self.makeC == 1):
            self.createCCode()
    
    
    def block(self,name):
        self.declarations()
        self.subprograms()
        self.genquad('begin_block',name,'_','_')
        self.statements()
        if (self.programName == name):
            self.genquad('halt','_','_','_')
        
        self.genquad('end_block',name,'_','_')
    
    def declarations(self):
        while (self.token.tokenType == "declare_tk"):
            self.token = self.lex.lex()
            self.varlist()
            if (self.token.tokenType == "semi_colon"):
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Missing ';' in line ",self.token.lineNo,".")
                exit(1)
    
    def varlist(self):
        if (self.token.tokenType == "identifier"):
            self.variables.append(self.token.tokenString)
            self.token = self.lex.lex()
            while (self.token.tokenType == "comma"):
                self.token = self.lex.lex()
                if (self.token.tokenType == "identifier"):
                    self.variables.append(self.token.tokenString)
                    self.token = self.lex.lex()
                else:
                    print("SyntaxAnalysisError: Variable declaration expected after comma in line ",self.token.lineNo,".")
                    exit(1)
    
    def subprograms(self):
        while (self.token.tokenType == "function_tk" or self.token.tokenType =="procedure_tk"):
            self.token = self.lex.lex()
            self.makeC = 0
            self.subprogram()
            
    def subprogram(self):
        if (self.token.tokenType == "identifier"):
            name = self.token.tokenString
            self.token = self.lex.lex()
            if (self.token.tokenType == "left_parenthesis"):
                self.token = self.lex.lex()
                self.formalparlist()
                if (self.token.tokenType == "right_parenthesis"):
                    self.token = self.lex.lex()
                    self.block(name)
                else :
                    print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                    exit(1)
            else:
                print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
                exit(1)
        else :
            print("SyntaxAnalysisError: Subprogram name was expected in line ",self.token.lineNo,".")
            exit(1)
            
    def formalparlist(self):
        
        if (self.token.tokenType == "in_tk" or self.token.tokenType =="inout_tk"):
            self.token = self.lex.lex()
            if (self.token.tokenType == "identifier"):
                self.token = self.lex.lex()
                while (self.token.tokenType == "comma"):
                    self.token = self.lex.lex()
                    self.formalparitem()
        
    def formalparitem(self):
        if (self.token.tokenType == "in_tk" or self.token.tokenType =="inout_tk"):
            self.token = self.lex.lex()
            if (self.token.tokenType == "identifier"):
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Variable declaration expected in line ",self.token.lineNo,".")
                exit(1)
        else:
            print("SyntaxAnalysisError: Variable declaration expected after comma in line ",self.token.lineNo,".")
            exit(1)
    
    def statements(self):
        if(self.token.tokenType == 'left_brace'):
            self.token = self.lex.lex()
            self.statement()
            while(self.token.tokenType=='semi_colon'):
                    self.token = self.lex.lex()
                    self.statement()
            if(self.token.tokenType=='right_brace'):
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Missing '}' in line ",self.token.lineNo,".")
                exit(1)
        else:
            self.statement()
            if (self.token.tokenType =='semi_colon') :
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Missing ';' in line ",self.token.lineNo,".")
                exit(1)



    def statement(self):
        if(self.token.tokenType=='identifier'):
            Eplace= self.token.tokenString
            self.token = self.lex.lex()
            self.assignStat(Eplace)
        elif(self.token.tokenType=='if_tk'):
            self.token = self.lex.lex()
            self.ifStat()
        elif(self.token.tokenType=='while_tk'):
            self.token = self.lex.lex()
            self.whileStat()
        elif(self.token.tokenType=='switchcase_tk'):
            self.token = self.lex.lex()
            self.switchcaseStat()
        elif(self.token.tokenType=='forcase_tk'):
            self.token = self.lex.lex()
            self.forcaseStat()
        elif(self.token.tokenType=='incase_tk'):
            self.token = self.lex.lex()
            self.incaseStat()
        elif(self.token.tokenType=='call_tk'):
            self.token = self.lex.lex()
            self.callStat()
        elif(self.token.tokenType=='return_tk'):
            self.token = self.lex.lex()
            self.returnStat()
        elif(self.token.tokenType=='input_tk'):
            self.token = self.lex.lex()
            self.inputStat()
        elif(self.token.tokenType=='print_tk'):
            self.token = self.lex.lex()
            self.printStat()
        
        
    def assignStat(self,Eplace):
        if (self.token.tokenType == "assignment"):
            self.token = self.lex.lex()
            self.genquad(':=',Eplace,'_',self.expression())
        else :
            print("SyntaxAnalysisError: Missing ':='in line ",self.token.lineNo,".")
            exit(1)
    
    def ifStat(self):
        if(self.token.tokenType=="left_parenthesis"):
            self.token = self.lex.lex()
            BTrue,BFalse = self.condition()
            if(self.token.tokenType=="right_parenthesis"):
                self.token = self.lex.lex()
                self.backpatch(BTrue, self.nextquad())
                self.statements()
                ifList = self.makelist(self.nextquad())
                self.genquad('jump', '_', '_', '_')
                self.backpatch(BFalse, self.nextquad())
                self.elsepart()
                self.backpatch(ifList, self.nextquad())

            else:
                print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                exit(1)
        else:
            print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
            exit(1)
    
    def elsepart(self):
        if (self.token.tokenType == "else_tk"):
            self.token = self.lex.lex()
            self.statements()
            
    def whileStat(self):
        if (self.token.tokenType == "left_parenthesis"):
            self.token = self.lex.lex()
            Bquad=self.nextquad()
            Btrue,Bfalse=self.condition()
            if (self.token.tokenType == "right_parenthesis"):
                self.token = self.lex.lex()
                self.backpatch(Btrue,self.nextquad())
                self.statements()
                self.genquad("jump",'_','_',Bquad)
                self.backpatch(Bfalse,self.nextquad())
            else :
                print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                exit(1)
        else :
            print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
            exit(1)
            
    def switchcaseStat(self):
        exitlist = self.emptylist()
        while (self.token.tokenType == "case_tk"):
            self.token = self.lex.lex()
            if (self.token.tokenType == "left_parenthesis"):
                self.token = self.lex.lex()
                condTrue, condFalse = self.condition()
                self.backpatch(condTrue, self.nextquad())
                if (self.token.tokenType == "right_parenthesis"):
                    self.token = self.lex.lex()
                    self.statements()
                    e = self.makelist(self.nextquad())
                    self.genquad("jump",'_','_','_')
                    self.merge(exitlist,e)
                    self.backpatch(condFalse,self.nextquad())
                else :
                    print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                    exit(1)
            else :
                print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
                exit(1)
                
        if (self.token.tokenType == "default_tk"):
            self.token = self.lex.lex()
            self.statements()
            self.backpatch(exitlist, self.nextquad())
        else:
            print("SyntaxAnalysisError: Missing keyword 'default' in line ",self.token.lineNo,".")
            exit(1)
                
    def forcaseStat(self):
        exitlist = self.emptylist()
        firstQuad = self.nextquad()
        while (self.token.tokenType == "case_tk"):
            self.token = self.lex.lex()
            if (self.token.tokenType == "left_parenthesis"):
                self.token = self.lex.lex()
                condTrue, condFalse = self.condition()
                self.backpatch(condTrue, self.nextquad())
                if (self.token.tokenType == "right_parenthesis"):
                    self.token = self.lex.lex()
                    self.statements()
                    self.genquad('jump','_','_', firstQuad)
                    self.backpatch(condFalse, self.nextquad())
                else :
                    print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                    exit(1)
            else :
                print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
                exit(1)
                
        if (self.token.tokenType == "default_tk"):
            self.token = self.lex.lex()
            self.statements()
            self.genquad('jump', '_', '_', self.nextquad()+1)
            self.backpatch(exitlist, self.nextquad())
        else:
            print("SyntaxAnalysisError: Missing keyword 'default' in line ",self.token.lineNo,".")
            exit(1)
    
    def incaseStat(self):
        exitlist=self.emptyList()
        firstQuad=self.nextquad()
        if (self.token.tokenType == "case_tk"):
            self.token = self.lex.lex()
            if (self.token.tokenType == "left_parenthesis"):
                self.token = self.lex.lex()
                condTrue, condFalse = self.condition()
                self.backpatch(condTrue, self.nextquad())
                if (self.token.tokenType == "right_parenthesis"):
                    self.token = self.lex.lex()
                    self.statements()
                    self.genquad('jump','_','_', firstQuad)
                    self.backpatch(condFalse, self.nextquad())
                else :
                    print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                    exit(1)
            else :
                print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
                exit(1)
                
    def returnStat(self):
        if (self.token.tokenType == "left_parenthesis"):
            self.token = self.lex.lex()
            Eplace = self.expression()
            self.genquad("retv",Eplace,"_","_")
            if (self.token.tokenType == "right_parenthesis"):
                self.token = self.lex.lex()
            else :
                print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                exit(1)
        else :
            print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
            exit(1)
                
    
    def callStat(self):
        if(self.token.tokenType=='identifier'):
            Fplace = self.token.tokenString
            self.token = self.lex.lex()
            if (self.token.tokenType == "left_parenthesis"):
                self.token = self.lex.lex()
                self.actualparlist()
                self.genquad('call', Fplace, '_', '_')
                if (self.token.tokenType == "right_parenthesis"):
                    self.token = self.lex.lex()
                else :
                    print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                    exit(1)
            
            else :
                print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
                exit(1) 
        else:
            print("SyntaxAnalysisError: Call  to a function was expected in line ",self.token.lineNo,".")
            exit(1)
            

    def printStat(self):
        if(self.token.tokenType=="left_parenthesis"):
            self.token = self.lex.lex()
            Eplace=self.expression()
            self.genquad("out",Eplace,'_','_')
            if(self.token.tokenType=="right_parenthesis"):
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                exit(1)
        else:
            print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
            exit(1)

    def inputStat(self):
        if(self.token.tokenType== "left_parenthesis"):
            self.token = self.lex.lex()
            if(self.token.tokenType=='identifier'):
                idplace = self.token.tokenString
                self.genquad("inp", idplace, '_', '_')
                self.token = self.lex.lex()
                if(self.token.tokenType=="right_parenthesis"):
                    self.token = self.lex.lex()
                else:
                    print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                    exit(1)
            else:
                print("SyntaxAnalysisError: Variable name was expected in line ",self.token.lineNo,".")
                exit(1)
        else:
            print("SyntaxAnalysisError: Missing '('in line ",self.token.lineNo,".")
            exit(1)
            
    def actualparlist(self):
        if(self.token.tokenType=='in_tk'):
            self.token = self.lex.lex()
            a = self.expression()
            self.genquad("par",a,"CV",'_')
        elif(self.token.tokenType=='inout_tk'):
            self.token = self.lex.lex()
            if(self.token.tokenType=='identifier'):
                a = self.token.tokenString
                self.genquad("par",a,"REF",'_')
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Variable name was expected in line ",self.token.lineNo,".")
                exit(1)
        while(self.token.tokenType=='comma'):
            self.token = self.lex.lex()
            self.actualparitem()
                
    def actualparitem(self):
        if(self.token.tokenType=='in_tk'):
            self.token = self.lex.lex()
            a = self.expression()
            self.genquad("par",a,"CV",'_')
        elif(self.token.tokenType=='inout_tk'):
            self.token = self.lex.lex()
            if(self.token.tokenType=='identifier'):
                a = self.token.tokenString
                self.genquad("par",a,"REF",'_')
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Variable name was expected in line ",self.token.lineNo,".")
                exit(1)
        else:
            print("SyntaxAnalysisError: Missing keyword 'in' or 'inout' in line ",self.token.lineNo,".")
            exit(1)
            
    def condition(self):
        Btrue,Bfalse=self.boolterm()
        while(self.token.tokenType=='or_tk'):
            self.token = self.lex.lex()
            self.backpatch(Bfalse,self.nextquad())
            Q2true,Q2false = self.boolterm()
            Btrue=self.merge(Btrue,Q2true)
            Bfalse=Q2false
        return Btrue,Bfalse
        
    def boolterm(self):
        Qtrue,Qfalse=self.boolfactor()
        while(self.token.tokenType=='and_tk'):
            self.token = self.lex.lex()
            self.backpatch(Qtrue,self.nextquad())
            R2true,R2false = self.boolfactor()
            Qfalse=self.merge(Qfalse,R2false)
            Qtrue=R2true
        return Qtrue,Qfalse
    
    def boolfactor(self):
        RTrue = []
        RFalse = []
        logicalNOT = 0
        if(self.token.tokenType=='not_tk'):
            self.token = self.lex.lex()
            logicalNOT = 1
            if(self.token.tokenType=='left_bracket'):
                self.token = self.lex.lex()
                self.condition()
                if(self.token.tokenType=='right_bracket'):
                    self.token = self.lex.lex()
                else:
                    print("SyntaxAnalysisError: Missing ']'in line ",self.token.lineNo,".")
                    exit(1)
            else:
                print("SyntaxAnalysisError: Missing '['in line ",self.token.lineNo,".")
                exit(1)
        elif(self.token.tokenType=='left_bracket'):
            self.token = self.lex.lex()
            self.condition()
            if(self.token.tokenType=='right_bracket'):
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Missing ']'in line ",self.token.lineNo,".")
                exit(1)
        else:
            E1place = self.expression()
            relOP = self.REL_OP()
            E2place = self.expression()
            RTrue=self.makelist(self.nextquad())
            self.genquad(relOP,E1place,E2place,'_')
            RFalse=self.makelist(self.nextquad())
            self.genquad("jump",'_','_','_')
        if logicalNOT == 1:
            return RFalse,RTrue
        return RTrue, RFalse
        
    def expression(self):
        addOP = self.optionalSign()
        T1place= addOP+self.term()
        while (self.token.tokenType == "addOperator"):
            addOP = self.token.tokenString
            self.token = self.lex.lex()
            T2place=self.term()
            w= self.newtemp()
            self.genquad(addOP,T1place,T2place,w)
            T1place=w
        Eplace=T1place
        return Eplace
    
    def term(self):
        F1place = self.factor()
        while (self.token.tokenType == "mulOperator"):
                mulOP = self.token.tokenString
                self.token = self.lex.lex()
                F2place = self.factor()
                w = self.newtemp()
                self.genquad(mulOP,F1place,F2place,w)
                F1place=w
        Tplace=F1place
        return Tplace
        
    def factor(self):
        if (self.token.tokenType == "number"):
            Fplace=self.token.tokenString
            self.token = self.lex.lex()
        elif (self.token.tokenType == "left_parenthesis"):
            self.token = self.lex.lex()
            Fplace=self.expression()
            if (self.token.tokenType == "right_parenthesis"):
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                exit(1)
        elif (self.token.tokenType == "identifier"):
            Fplace=self.token.tokenString
            self.token = self.lex.lex()
            isFunction = self.idtail()
            if(isFunction == 1):
                self.genquad('call',Fplace,'_','_')
        else :
            print("SyntaxAnalysisError: Expression was expected in line ",self.token.lineNo,".")
            exit(1)
        return Fplace
        
    def idtail(self):
        isFunction = 0
        if(self.token.tokenType == "left_parenthesis"):
            isFunction = 1
            self.token = self.lex.lex()
            self.actualparlist()
            if(self.token.tokenType == "right_parenthesis"):
                self.token = self.lex.lex()
            else:
                print("SyntaxAnalysisError: Missing ')'in line ",self.token.lineNo,".")
                exit(1)
        return isFunction    
        
    def optionalSign(self):
        if (self.token.tokenType == "addOperator"):
            addOP = self.token.tokenString
            self.token = self.lex.lex()
            return addOP
        return ''
        
    def REL_OP(self):
        if (self.token.tokenType == "relOperator"):
            relOP = self.token.tokenString
            self.token = self.lex.lex()
        else:
            print("SyntaxAnalysisError: Missing = or <= or >= or > or < or <> in line ",self.token.lineNo,".")
            exit(1)
        return relOP
        
    def nextquad(self):
        self.nextquadnum+=1
        return self.nextquadnum

    def genquad(self,op,x,y,z):
        self.quadlist.append(str(op)+' '+str(x)+' '+str(y)+' '+str(z))


    def newtemp(self):
        self.tempcounter+=1
        _newtemp="T_"+str(self.tempcounter)
        self.variables.append(_newtemp)
        return _newtemp

    def emptylist(self):
        _list=[]
        return _list

    def makelist(self,x):
        _list=[]
        _list.append(x)
        return _list

    def merge(self,list1,list2):
        list1.extend(list2)
        return list1

    def backpatch(self,_list,z):
        for i in _list:
            ls = self.quadlist[i]
            split= ls.split(' ')
            self.quadlist[i] = str(split[0])+' '+str(split[1])+' '+str(split[2])+' '+str(z)
            
    def createIntermediateCode(self):
        intermediatefile = open(self.programName+".int", "w")
        for i in range(len(self.quadlist)):
            intermediatefile.write(str(i)+': '+str(self.quadlist[i])+'\n')


    def createCCode(self):
        cCode=open(self.programName+".c","w")
        cCode.write("int main()"+'\n')
        cCode.write("{"+'\n')
        if(len(self.variables)!=0):
            cCode.write("   int ")
            i = 0
            while i < len(self.variables)-1:
                cCode.write(self.variables[i] + ",")
                i+=1
            cCode.write(self.variables[i])
            cCode.write(";" + '\n')

        
        for i in range(len(self.quadlist)):
            if (self.quadlist[i].split(' ')[0] == ':='):
                cCode.write('   L_' + str(i) + ': ' + self.quadlist[i].split(' ')[1] + '=' + self.quadlist[i].split(' ')[3] + ';\n')
            elif (self.quadlist[i].split(' ')[0] == '+' or self.quadlist[i].split(' ')[0] == '-' or self.quadlist[i].split(' ')[0] == '*' or self.quadlist[i].split(' ')[0] == "/"):
                cCode.write('   L_' + str(i) + ': ' + self.quadlist[i].split(' ')[3] + '=' + self.quadlist[i].split(' ')[1] + self.quadlist[i].split(' ')[0] + self.quadlist[i].split(' ')[2] + ';\n')
            elif (self.quadlist[i].split(' ')[0] == '=' or self.quadlist[i].split(' ')[0] == '<>' or self.quadlist[i].split(' ')[0] == '>=' or self.quadlist[i].split(' ')[0] == '<' or self.quadlist[i][
                0] == '>' or self.quadlist[i].split(' ')[0] == '<='):
                if (self.quadlist[i].split(' ')[0] == '='):
                    cCode.write('   L_' + str(i) + ': if(' + str(self.quadlist[i].split(' ')[1]) + '==' + str(self.quadlist[i].split(' ')[2]) + ')' + ' goto L_' + str(self.quadlist[i].split(' ')[3]) + ';\n')
                elif (self.quadlist[i].split(' ')[0] == '<>'):
                    cCode.write('   L_' + str(i) + ': if(' + str(self.quadlist[i].split(' ')[1]) + '!=' + str(self.quadlist[i].split(' ')[2]) + ')' + ' goto L_' + str(self.quadlist[i].split(' ')[3]) + ';\n')
                else:
                    cCode.write('   L_' + str(i) + ': if(' + str(self.quadlist[i].split(' ')[1]) + str(self.quadlist[i].split(' ')[0]) + str(self.quadlist[i].split(' ')[2]) + ')' + ' goto L_' + str(self.quadlist[i].split(' ')[3]) + ';\n')

            elif (self.quadlist[i].split(' ')[0] == 'halt'):
                cCode.write('  L_' + str(i) + ':  {}\n')
            elif (self.quadlist[i].split(' ')[0] == 'beginBlock' or self.quadlist[i].split(' ')[0] == 'endBlock'):
                continue
            elif (self.quadlist[i].split(' ')[0] == 'out'):
                cCode.write('   L_' + str(i) + ': printf("%d \\n",' + str(self.quadlist[i].split(' ')[1]) + ');\n')
            elif (self.quadlist[i].split(' ')[0] == 'jump'):
                cCode.write('   L_' + str(i) + ': goto ' + 'L_' + str(self.quadlist[i].split(' ')[3]) + ';\n')
            elif (self.quadlist[i].split(' ')[0]=='inp'):
                cCode.write('   L_'+str(i)+': scanf("%d",' +'&'+ str(self.quadlist[i].split(' ')[1]) + ');\n')
        cCode.write("}")
        
    
    def recordEntity(self,name,entityType,offset, startQuad, arguments, scope):

        entity = Entity(name, offset, startQuad, arguments)
        if entityType=='variable':
            scope.entityList.append(entity)
        elif entityType=='function':

             scope.entityList.append(entity)
        elif entityType=='parameter':
            scope.entityList.append(entity)
        elif entityType=='temp_variable':
             scope.entityList.append(entity)
        self.scopeList.append(scope)
    


def main():
    comp=SyntaxAnalysis()
    comp.program()

if __name__ == "__main__":
    main()